"""HFSS port, boundary, solver-setup, and result-report script generator."""

import os
from typing import Dict, List, Optional

from leam.backends.hfss.paths import prompt_path, resource_path
from leam.core.errors import GenerationError
from leam.core.python_script_generator import PythonScriptGenerator
from leam.core.setup_split import split_result_templates
from leam.utils.constants import DEFAULT_MODEL
from leam.utils.file_io import prepare_output_path, resolve_save_dir

EMPTY_RESULT_TEMPLATES_PY = "# No result templates were generated.\n"


class SimulationSetupGenerator:
    """Generate the HFSS feed-port, boundary, setup, and report scripts."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        save_dir: Optional[str] = None,
    ):
        self.script_generator = PythonScriptGenerator(default_model=model)
        self.prompt_files = [
            prompt_path("simulation_setup_prompt.md"),
            resource_path("simulation_setup.md"),
        ]
        self.save_dir = resolve_save_dir(save_dir)

    def generate_setup(
        self,
        description: Optional[str] = None,
        image_paths: Optional[List[str]] = None,
        additional_prompt_files: Optional[List[str]] = None,
        pdf_paths: Optional[List[str]] = None,
        save_as: str = "simulation_setup.py",
        result_templates_file: str = "result_templates.py",
    ) -> Dict[str, str]:
        """Generate the setup script and split reports into their own script.

        Returns a mapping with ``setup`` and ``result_templates`` file paths.
        """
        prompt_files = self.prompt_files + list(additional_prompt_files or [])
        setup_path = prepare_output_path(os.path.join(self.save_dir, save_as))
        code = self.script_generator.generate_script(
            prompt_files=prompt_files,
            filename=setup_path,
            description=description,
            image_paths=image_paths,
            pdf_paths=pdf_paths,
        )
        setup_code, template_code = split_result_templates(code)
        if not setup_code:
            raise GenerationError(
                "Generated HFSS simulation setup script has no port/solver code."
            )

        with open(setup_path, "w", encoding="utf-8") as output_file:
            output_file.write(setup_code + "\n")

        templates_path = prepare_output_path(
            os.path.join(self.save_dir, result_templates_file)
        )
        with open(templates_path, "w", encoding="utf-8") as output_file:
            output_file.write(
                template_code + "\n" if template_code else EMPTY_RESULT_TEMPLATES_PY
            )

        return {
            "setup": os.path.abspath(setup_path),
            "result_templates": os.path.abspath(templates_path),
        }
