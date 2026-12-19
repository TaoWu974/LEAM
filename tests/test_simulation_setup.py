import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from leam.backends.cst.paths import prompt_path as cst_prompt_path
from leam.backends.cst.paths import resource_path as cst_resource_path
from leam.backends.hfss.paths import prompt_path as hfss_prompt_path
from leam.backends.hfss.paths import resource_path as hfss_resource_path
from leam.backends.hfss.tools import hfss_runner as hfss_runner_module
from leam.core.setup_split import split_result_templates
from leam.desktop.services.runner import DesktopWorkflowRunner
from leam.desktop.storage.session_store import ARTIFACT_LABELS_BY_STEP
from leam.desktop.workflow.engine import WorkflowEngine
from leam.desktop.workflow.models import ArtifactRef

CST_SETUP = (
    'With Units\n    .Geometry "mm"\nEnd With\n'
    'Solver.FrequencyRange "2", "3"\n'
    "' === RESULT TEMPLATES ===\n"
    "With ResultTemplateStub\nEnd With\n"
)
HFSS_SETUP = (
    'hfss.create_setup(name="Setup1", Frequency="2.45GHz")\n'
    "# === RESULT TEMPLATES ===\n"
    'hfss.post.create_report(expressions=["dB(S(1,1))"])\n'
)


def _environment(**overrides):
    payload = {
        "platform": "nt",
        "cst_path": "C:\\CST",
        "cst_path_ok": "yes",
        "cst_path_message": "",
        "cst_interface_ok": "yes",
        "cst_python_libraries_path": "",
        "cst_available": True,
        "cst_available_message": "",
        "hfss_path": "C:\\AnsysEM",
        "hfss_path_ok": "yes",
        "hfss_path_message": "",
        "pyaedt_ok": "yes",
        "hfss_available": True,
        "hfss_available_message": "",
        "unsafe_execution_enabled": True,
        "unsafe_execution_message": "",
        "available_backends": ["cst", "hfss"],
        "all_backends_unavailable": False,
    }
    payload.update(overrides)
    return payload


class SplitResultTemplatesTests(unittest.TestCase):
    def test_splits_vba_marker(self):
        setup, templates = split_result_templates(CST_SETUP)
        self.assertIn("Solver.FrequencyRange", setup)
        self.assertNotIn("RESULT TEMPLATES", setup)
        self.assertEqual(templates, "With ResultTemplateStub\nEnd With")

    def test_splits_python_marker(self):
        setup, templates = split_result_templates(HFSS_SETUP)
        self.assertTrue(setup.startswith("hfss.create_setup"))
        self.assertTrue(templates.startswith("hfss.post.create_report"))

    def test_missing_marker_keeps_everything_as_setup(self):
        setup, templates = split_result_templates("Solver.FrequencyRange \"1\", \"2\"\n")
        self.assertEqual(setup, 'Solver.FrequencyRange "1", "2"')
        self.assertEqual(templates, "")

    def test_prompt_and_reference_files_exist(self):
        for path in [
            cst_prompt_path("simulation_setup_prompt.md"),
            cst_resource_path("simulation_setup.md"),
            hfss_prompt_path("simulation_setup_prompt.md"),
            hfss_resource_path("simulation_setup.md"),
        ]:
            self.assertTrue(Path(path).is_file(), path)


class SimulationSetupGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.ensure_key_patcher = patch(
            "leam.core.llm_caller.ensure_openai_api_key",
            return_value="test-key",
        )
        self.openai_patcher = patch("leam.core.llm_caller.openai.OpenAI")
        self.ensure_key_patcher.start()
        self.openai_patcher.start()

    def tearDown(self):
        self.openai_patcher.stop()
        self.ensure_key_patcher.stop()
        self.tempdir.cleanup()

    def test_cst_generator_writes_setup_and_result_template_macros(self):
        from leam.backends.cst.tools.simulation_setup import SimulationSetupGenerator

        generator = SimulationSetupGenerator(save_dir=self.tempdir.name)
        generator.vba_generator.generate_vba = MagicMock(return_value=CST_SETUP)
        paths = generator.generate_setup(description="patch at 2.45 GHz")

        prompt_files = generator.vba_generator.generate_vba.call_args.kwargs[
            "prompt_files"
        ]
        self.assertTrue(prompt_files[0].endswith("simulation_setup_prompt.md"))
        setup = Path(paths["setup"]).read_text(encoding="utf-8")
        templates = Path(paths["result_templates"]).read_text(encoding="utf-8")
        self.assertIn("Solver.FrequencyRange", setup)
        self.assertNotIn("ResultTemplateStub", setup)
        self.assertNotIn("ResultTemplateStub", templates)
        self.assertEqual(
            templates,
            Path(cst_resource_path("result_templates.bas")).read_text(
                encoding="utf-8"
            ),
        )

    def test_hfss_generator_writes_placeholder_without_templates(self):
        from leam.backends.hfss.tools.simulation_setup import SimulationSetupGenerator

        generator = SimulationSetupGenerator(save_dir=self.tempdir.name)
        generator.script_generator.generate_script = MagicMock(
            return_value='hfss.create_setup(name="Setup1")\n'
        )
        paths = generator.generate_setup(description="monopole")

        self.assertEqual(Path(paths["setup"]).name, "simulation_setup.py")
        self.assertIn(
            "No result templates",
            Path(paths["result_templates"]).read_text(encoding="utf-8"),
        )


class SimulationSetupDesktopTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.runner = DesktopWorkflowRunner()
        self.engine = WorkflowEngine(runner=self.runner)
        self.session = self.engine.create_session(self.tempdir.name)

    def tearDown(self):
        self.tempdir.cleanup()

    def _add_artifact(self, step_id, label, filename, text):
        path = Path(self.tempdir.name) / filename
        path.write_text(text, encoding="utf-8")
        artifact_id = f"{step_id}-{label}"
        self.session.artifacts[artifact_id] = ArtifactRef(
            id=artifact_id,
            step_id=step_id,
            label=label,
            path=str(path),
            kind="text",
        )
        return artifact_id

    def test_setup_step_registers_setup_and_template_artifacts(self):
        definition = self.engine.get_step_definition(self.session, "simulation_setup")

        def _fake_generate(**kwargs):
            run_dir = Path(self.session.steps["simulation_setup"].settings["last_run_dir"])
            (run_dir / kwargs["save_as"]).write_text("' setup\n", encoding="utf-8")
            (run_dir / kwargs["result_templates_file"]).write_text(
                "' templates\n", encoding="utf-8"
            )

        with patch(
            "leam.backends.cst.tools.simulation_setup.SimulationSetupGenerator"
        ) as generator_cls:
            generator_cls.return_value.generate_setup.side_effect = _fake_generate
            result = self.runner.run(definition, self.session)

        self.assertEqual(result.status, "success")
        labels = [self.session.artifacts[item].label for item in result.artifact_ids]
        self.assertEqual(labels, ["simulation_setup_bas", "result_templates_bas"])
        self.assertEqual(result.primary_artifact_id, "simulation_setup-simulation_setup_bas")

    def test_cst_project_leaves_result_templates_for_after_the_solve(self):
        definition = self.engine.get_step_definition(self.session, "cst_project")
        selected = [
            self._add_artifact("parameters", "parameters_bas", "parameters.bas", "' p\n"),
            self._add_artifact("materials", "materials_bas", "materials.bas", "' m\n"),
            self._add_artifact("model_3d", "model_3d_bas", "model_3d.bas", "' 3d\n"),
            self._add_artifact("boolean", "boolean_bas", "boolean.bas", "' b\n"),
            self._add_artifact(
                "simulation_setup",
                "simulation_setup_bas",
                "simulation_setup.bas",
                'Solver.FrequencyRange "2", "3"\n',
            ),
            self._add_artifact(
                "simulation_setup",
                "result_templates_bas",
                "result_templates.bas",
                "With Template\nEnd With\n",
            ),
        ]
        self.session.steps["cst_project"].selected_artifact_ids = selected
        self.runner.get_environment_report = MagicMock(return_value=_environment())

        with patch("leam.desktop.services.runner._get_cst_runner_cls") as get_cls:
            runner_cls = MagicMock()
            get_cls.return_value = runner_cls
            result = self.runner.run(definition, self.session)

        self.assertTrue(any("result_templates.bas" in line for line in result.logs))
        tasks = runner_cls.return_value.set_history_tasks.call_args.args[0]
        self.assertEqual(
            list(tasks),
            [
                "Parameters",
                "Materials",
                "3D Model",
                "Boolean Operations",
                "Port & Simulation Setup",
            ],
        )

    def test_hfss_project_skips_comment_only_result_templates(self):
        self.session.steps["input"].settings["backend"] = "hfss"
        self.engine.refresh_session(self.session)
        definition = self.engine.get_step_definition(self.session, "hfss_project")
        selected = [
            self._add_artifact("parameters", "parameters_py", "parameters.py", "# p\n"),
            self._add_artifact("model_3d", "model_3d_py", "model_3d.py", "# 3d\n"),
            self._add_artifact("boolean", "boolean_py", "boolean.py", "# b\n"),
            self._add_artifact(
                "simulation_setup",
                "simulation_setup_py",
                "simulation_setup.py",
                'hfss.create_setup(name="Setup1")\n',
            ),
            self._add_artifact(
                "simulation_setup",
                "result_templates_py",
                "result_templates.py",
                "# No result templates were generated.\n",
            ),
        ]
        self.session.steps["hfss_project"].selected_artifact_ids = selected
        self.runner.get_environment_report = MagicMock(return_value=_environment())

        with patch("leam.backends.hfss.tools.hfss_runner.HfssRunner") as runner_cls:
            self.runner.run(definition, self.session)

        tasks = runner_cls.return_value.set_build_tasks.call_args.args[0]
        self.assertEqual(list(tasks)[-1], "Port & Simulation Setup")
        self.assertNotIn("Result Templates", tasks)

    def test_workspace_reconstruction_knows_setup_artifacts(self):
        self.assertEqual(
            ARTIFACT_LABELS_BY_STEP["simulation_setup"]["result_templates.py"],
            "result_templates_py",
        )


class HfssPortGuardTests(unittest.TestCase):
    def test_port_and_boundary_calls_fail_fast_on_false(self):
        target = MagicMock()
        target.lumped_port.return_value = False
        target.assign_radiation_boundary_to_objects.return_value = False
        proxy = hfss_runner_module._PyAEDTProxy(target, path="hfss")
        with self.assertRaises(RuntimeError):
            proxy.lumped_port(assignment="PortSheet1")
        with self.assertRaises(RuntimeError):
            proxy.assign_radiation_boundary_to_objects(assignment="Region")


class HfssProxyAttributeTests(unittest.TestCase):
    def test_attribute_assignment_reaches_the_wrapped_object(self):
        class Report:
            variations = None
            primary_sweep = None

        report = Report()
        proxy = hfss_runner_module._PyAEDTProxy(report, path="report")
        proxy.variations = {"Freq": ["All"]}
        proxy.primary_sweep = proxy
        self.assertEqual(report.variations, {"Freq": ["All"]})
        self.assertIs(report.primary_sweep, report)

    def test_other_attributes_cannot_be_assigned(self):
        class Target:
            save = "original"

        target = Target()
        proxy = hfss_runner_module._PyAEDTProxy(target, path="hfss")
        with self.assertRaisesRegex(AttributeError, "hfss.save"):
            proxy.save = None
        self.assertEqual(target.save, "original")

        for code in (
            "hfss.save_project = None",
            "hfss.modeler.delete = 1",
            "hfss.port += 1",
            "a, hfss.logger = 1, 2",
            "for hfss.port in range(3):\n    a = 1",
        ):
            with self.subTest(code=code), self.assertRaisesRegex(
                ValueError, "Assigning attribute"
            ):
                hfss_runner_module._prepare_hfss_script_code(code, "bad.py")
        hfss_runner_module._prepare_hfss_script_code(
            'hfss.modeler.model_units = "mm"', "good.py"
        )

    def test_wrapped_object_is_not_exposed(self):
        class Target:
            pass

        proxy = hfss_runner_module._PyAEDTProxy([Target()], path="items")
        with self.assertRaises(AttributeError):
            proxy.raw_target
        for item in proxy:
            self.assertIsInstance(item, hfss_runner_module._PyAEDTProxy)


class HfssReferenceTests(unittest.TestCase):
    def test_reference_snippets_pass_the_runner_sandbox(self):
        text = Path(hfss_resource_path("simulation_setup.md")).read_text(
            encoding="utf-8"
        )
        blocks = re.findall(r"```python\n(.*?)```", text, flags=re.S)
        self.assertGreater(len(blocks), 8)
        for block in blocks:
            hfss_runner_module._prepare_hfss_script_code(
                block, "snippet.py", extra_load_names={"region"}
            )


class CstPostProcessingTests(unittest.TestCase):
    def test_macro_runs_in_the_modeler(self):
        from leam.backends.cst.tools.cst_runner import CstRunner

        runner = object.__new__(CstRunner)
        runner.prj = MagicMock()
        macro = cst_resource_path("result_templates.bas")
        runner.run_post_processing(str(macro))
        runner.prj.modeler._execute_vba_code.assert_called_once_with(
            Path(macro).read_text(encoding="utf-8")
        )
        runner.prj.schematic.execute_vba_code.assert_not_called()


if __name__ == "__main__":
    unittest.main()
