## { SCRIPT

##
## === DEPENDENCIES
##

## stdlib
import tomllib
from dataclasses import dataclass
from pathlib import Path

## personal
from huginn import manage_log, manage_shell
from jormi.ww_io import manage_io

##
## === CONSTANTS
##

BASE_FONT_SIZE_PT: float = 10.0
SLIDE_TEXT_SIZE_PT: float = 21.0
DEFAULT_COLOUR: str = "000000"

##
## === DATA STRUCTURES
##


@dataclass(frozen=True)
class Equation:
    name: str
    latex: str
    colour: str


##
## === HELPER FUNCTIONS
##


def load_equations(
    toml_path: Path,
) -> list[Equation]:
    with toml_path.open("rb") as toml_file:
        entries = tomllib.load(toml_file)
    equations: list[Equation] = []
    for equation_name, entry in entries.items():
        colour = entry.get("colour", DEFAULT_COLOUR)
        equation = Equation(
            name=equation_name,
            latex=entry["latex"],
            colour=colour,
        )
        equations.append(equation)
    return equations


def write_tex_file(
    *,
    equation: Equation,
    aliases_path: Path,
    build_dir: Path,
) -> Path:
    tex_lines = [
        r"\documentclass[border=1pt]{standalone}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{lmodern}",
        r"\usepackage{amsmath}",
        r"\usepackage{amssymb}",
        r"\usepackage{bm}",
        r"\usepackage{xcolor}",
        r"\usepackage{cleveref}",
        r"\usepackage{natbib}",
        rf"\input{{{aliases_path}}}",
        r"\begin{document}",
        rf"\color[HTML]{{{equation.colour}}}$\displaystyle {equation.latex}$",
        r"\end{document}",
    ]
    tex_path = build_dir / f"{equation.name}.tex"
    tex_path.write_text("\n".join(tex_lines) + "\n")
    return tex_path


def render_equation(
    *,
    equation: Equation,
    aliases_path: Path,
    build_dir: Path,
    output_dir: Path,
) -> None:
    tex_path = write_tex_file(
        equation=equation,
        aliases_path=aliases_path,
        build_dir=build_dir,
    )
    is_compiled = manage_shell.run_cmd_and_discard_output(
        cmd_parts=["latex", "-interaction=batchmode", "-halt-on-error", tex_path.name],
        working_directory=build_dir,
        raise_error=False,
    )
    if not is_compiled:
        log_path = tex_path.with_suffix(".log")
        manage_log.log_outcome(
            f"`{equation.name}` did not compile; see {log_path}",
            status=manage_log.OutcomeStatus.FAILURE,
        )
        return
    svg_path = output_dir / f"{equation.name}.svg"
    svg_scale = SLIDE_TEXT_SIZE_PT / BASE_FONT_SIZE_PT
    manage_shell.run_cmd_and_discard_output(
        cmd_parts=[
            "dvisvgm",
            "--no-fonts",
            "--exact-bbox",
            f"--scale={svg_scale}",
            f"--output={svg_path}",
            tex_path.with_suffix(".dvi").name,
        ],
        working_directory=build_dir,
    )
    manage_log.log_outcome(
        f"rendered {svg_path}",
        status=manage_log.OutcomeStatus.SUCCESS,
    )


##
## === PROGRAM MAIN
##


def main() -> None:
    repo_dir = Path(__file__).parents[1]
    aliases_path = repo_dir / "paper" / "header" / "aliases.tex"
    output_dir = repo_dir / "figures" / "equations"
    build_dir = output_dir / "build"
    manage_io.create_directory(build_dir)
    equations = load_equations(toml_path=Path(__file__).parent / "equations.toml")
    for equation in equations:
        render_equation(
            equation=equation,
            aliases_path=aliases_path,
            build_dir=build_dir,
            output_dir=output_dir,
        )


##
## === ENTRY POINT
##

if __name__ == "__main__":
    main()

## } SCRIPT
