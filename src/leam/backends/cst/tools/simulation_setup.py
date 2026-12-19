"""CST port, solver, and result-template macro generator."""

import os
import shutil
from typing import Dict, List, Optional

from leam.backends.cst.paths import prompt_path, resource_path
from leam.core.errors import GenerationError
from leam.core.setup_split import split_result_templates
from leam.utils.constants import DEFAULT_MODEL

from ._vba_tool_base import CstVbaToolBase

RESULT_TEMPLATES_MACRO = "result_templates.bas"


class SimulationSetupGenerator(CstVbaToolBase):
    """Generate the CST setup macro and copy the post-processing macro."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        save_dir: Optional[str] = None,
    ):
        """Register the simulation-setup prompt and CST VBA reference."""
        super().__init__(
            prompt_files=[
                prompt_path("simulation_setup_prompt.md"),
                resource_path("simulation_setup.md"),
            ],
            model=model,
            save_dir=save_dir,
        )

    def generate_setup(
        self,
        description: Optional[str] = None,
        image_paths: Optional[List[str]] = None,
        additional_prompt_files: Optional[List[str]] = None,
        pdf_paths: Optional[List[str]] = None,
        save_as: str = "simulation_setup.bas",
        result_templates_file: str = "result_templates.bas",
    ) -> Dict[str, str]:
        """Generate setup VBA and write the verified post-processing macro.

        CST keeps template-based post-processing in project files and records no
        VBA for it, so the result macro ships with LEAM instead of being
        generated. It must run after the solver has finished.

        Returns a mapping with ``setup`` and ``result_templates`` file paths.
        """
        code = self._generate_vba(
            save_as=save_as,
            description=description,
            image_paths=image_paths,
            additional_prompt_files=additional_prompt_files,
            pdf_paths=pdf_paths,
        )
        setup_code, _ = split_result_templates(code)
        if not setup_code:
            raise GenerationError(
                "Generated CST simulation setup macro has no port/solver code."
            )

        setup_path = self._resolve_output_path(save_as)
        with open(setup_path, "w", encoding="utf-8") as output_file:
            output_file.write(setup_code + "\n")

        templates_path = self._resolve_output_path(result_templates_file)
        shutil.copyfile(resource_path(RESULT_TEMPLATES_MACRO), templates_path)

        return {
            "setup": os.path.abspath(setup_path),
            "result_templates": os.path.abspath(templates_path),
        }
