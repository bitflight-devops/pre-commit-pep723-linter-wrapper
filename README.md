# pep723-loader

Run mypy, ruff, basedpyright, or any other linter on Python scripts that declare their own dependencies.

`pep723-loader` reads the [PEP 723](https://peps.python.org/pep-0723/) metadata block at the top of each script, installs the listed packages with [uv](https://docs.astral.sh/uv/), and then runs your linter. Your linter sees the same imports that the script sees at run time.

## Why you need it

A PEP 723 script lists its dependencies in a comment block:

```python
# /// script
# requires-python = ">=3.12"
# dependencies = ["httpx>=0.27"]
# ///
import httpx

print(httpx.get("https://example.com").status_code)
```

`uv run fetch.py` reads that block and runs the script. A linter does not read it, so it reports every import as missing:

```console
$ uvx mypy fetch.py
fetch.py:5: error: Cannot find implementation or library stub for module named "httpx"  [import-not-found]
fetch.py:5: note: Did you mean "http"?
fetch.py:5: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
Found 1 error in 1 file (checked 1 source file)
```

Put `pep723-loader` in front of the linter command:

```console
$ uvx --from pep723-loader --with mypy pep723-loader mypy fetch.py
Success: no issues found in 1 source file
```

## Try it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). Nothing else needs to be installed.

1. Save the example above as `fetch.py`.
2. Run mypy through `pep723-loader`:

	```bash
	uvx --from pep723-loader --with mypy pep723-loader mypy fetch.py
	```

	You see `Success: no issues found in 1 source file`.

3. Swap in another linter. Every argument after the linter name goes to the linter unchanged:

	```bash
	uvx --from pep723-loader --with ruff pep723-loader ruff check fetch.py
	```

`uvx` runs both tools in a temporary environment, so neither tool is added to your system or to your project.

## Add it to pre-commit

Add a local hook to `.pre-commit-config.yaml`. `uv run --with` supplies `pep723-loader` and the linter, so you don't add either one to your project:

```yaml
repos:
  - repo: local
    hooks:
      - id: mypy
        name: mypy
        entry: uv run -q --no-sync --with pep723-loader --with mypy pep723-loader mypy
        language: system
        types: [python]
```

The flags on `uv run` do the following:

| Flag           | Effect                                                                    |
| -------------- | ------------------------------------------------------------------------- |
| `-q`           | Hides uv's own output, so you see only the linter's output.               |
| `--no-sync`    | Skips installing your project's dependencies before the hook runs.        |
| `--with <pkg>` | Adds `<pkg>` to a temporary environment. uv caches it after the first run. |

The script dependencies go into that temporary environment, not into your project's `.venv`.

To run a different linter, copy the hook and change the linter name in both places:

```yaml
      - id: basedpyright
        name: basedpyright
        entry: uv run -q --no-sync --with pep723-loader --with basedpyright pep723-loader basedpyright
        language: system
        types: [python]
```

## Add it to your project instead

If your project already pins its linters as dev dependencies, add `pep723-loader` next to them:

```bash
uv add --dev pep723-loader mypy
uv run pep723-loader mypy scripts/
```

`pep723-loader` installs the script dependencies into the project environment, where `mypy` runs.

## Install it as a command

To run `pep723-loader` from any folder, install it and your linter with `uv tool install`:

```bash
uv tool install pep723-loader
uv tool install mypy
pep723-loader mypy fetch.py
```

`pep723-loader` installs the script dependencies into the environment of `mypy`, so `mypy` sees them.

## Command reference

```text
pep723-loader COMMAND [ARGS]...
```

- `COMMAND` is the program to run, such as `mypy`, `ruff`, `basedpyright`, or `python`.
- `ARGS` go to `COMMAND` unchanged, including flags such as `--strict`.

Before it runs `COMMAND`, `pep723-loader` checks each argument that names an existing file or folder:

- A `.py` file is read for a PEP 723 block.
- A folder is searched for `.py` files. In a git repository, the search covers tracked files and untracked files that `.gitignore` does not exclude. It skips `.venv`, `node_modules`, `__pycache__`, `.git`, and tool cache folders.

The dependencies of every script found go into one `uv pip install` call. When `COMMAND` runs from a virtual environment, such as a project `.venv`, a `uvx` environment, or a `uv tool install` environment, the dependencies go into that environment. Otherwise uv picks the environment: the one in `VIRTUAL_ENV`, then a `.venv` in the current folder. Then `COMMAND` runs, and `pep723-loader` exits with the exit code of `COMMAND`. If the install fails, `pep723-loader` exits with the exit code of `uv pip install` and does not run `COMMAND`.

Scripts without a PEP 723 block, and arguments that are not paths, are passed through without an install step.

## Troubleshooting

### `No virtual environment found`

`COMMAND` is not in a virtual environment, for example a system-wide `/usr/bin/mypy`, and uv found no environment to install into. Run through `uvx` or `uv run --with` as shown above, install the linter with `uv tool install`, or create an environment with `uv venv`.

### The linter still reports a missing import

`pep723-loader` picks the environment from the folder that holds the `COMMAND` binary. If `COMMAND` starts a Python from a different environment, the dependencies land in the wrong one. Install the linter in one of the ways shown above.

## Requirements

- Python 3.12 or newer. CI tests 3.12, 3.13, 3.14, and 3.15.
- [uv](https://docs.astral.sh/uv/) 0.12.0 or newer. `pep723-loader` uses the uv that runs it, or else the `uv` on your `PATH`.

## Related projects

[pep723-uv-interpreter](https://github.com/nsarrazin/pep723-uv-interpreter) is a VS Code extension that points the editor at the environment of a PEP 723 script, so completion and inline errors work. Use it in the editor and `pep723-loader` in pre-commit and CI.

## Contributing

```bash
uv sync --group dev
uv run pytest
uv run prek run --all-files
```

Report bugs and request features in [GitHub Issues](https://github.com/bitflight-devops/pre-commit-pep723-linter-wrapper/issues).

## License

Apache License 2.0
