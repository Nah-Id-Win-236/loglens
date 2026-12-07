# Third-party software notices

LogLens's own source is offered under the [MIT licence](LICENSE). Third-party projects retain their own copyright and licence terms; the LogLens licence does not replace them.

## Direct Python dependencies

The following notices were copied unchanged from the installed distributions used for the local verification on 7 December 2026. Versions are a verification snapshot, not a lockfile: the supported dependency ranges are in `pyproject.toml`.

| Project | Verified version | Role | Licence | Notice |
| --- | --- | --- | --- | --- |
| [fastapi](https://github.com/fastapi/fastapi) | 0.165.2 | runtime | MIT | [Upstream notice](docs/licenses/fastapi.txt) |
| [uvicorn](https://github.com/Kludex/uvicorn) | 0.55.0 | runtime | BSD-3-Clause | [Upstream notice](docs/licenses/uvicorn.txt) |
| [scikit-learn](https://github.com/scikit-learn/scikit-learn) | 1.9.1 | runtime | BSD-3-Clause | [Upstream notice](docs/licenses/scikit-learn.txt) |
| [httpx](https://github.com/encode/httpx) | 0.29.0 | runtime | BSD-3-Clause | [Upstream notice](docs/licenses/httpx.txt) |
| [pytest](https://github.com/pytest-dev/pytest) | 9.2.0 | development | MIT | [Upstream notice](docs/licenses/pytest.txt) |
| [ruff](https://github.com/astral-sh/ruff) | 0.17.6 | development | MIT | [Upstream notice](docs/licenses/ruff.txt) |

Package code is installed separately by pip; it is not vendored into this source repository or the LogLens wheel. These direct-dependency notices are provided for clarity, not as an exhaustive inventory of every dependency's bundled components. Transitive dependencies and components bundled by upstream projects retain the notices supplied in their own distributions. If you redistribute an environment, installer, container or bundled application, review the exact artifacts and include all required notices for that distribution.

## Optional local AI

- [Ollama](https://github.com/ollama/ollama/blob/main/LICENSE) is separate software, licensed under MIT, with additional upstream notices in its distributions.
- [Qwen2.5-Coder-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct/blob/main/LICENSE) is licensed under Apache-2.0. Model weights and Ollama binaries are not included here or in the LogLens wheel. A model selected by a user may have different terms.
- Connecting to a local model does not transfer ownership of that model or relicense it under LogLens's MIT licence.

## Project materials

The demo logs and incident cases were generated for this project. Screenshots show this application's demo data. No university assignment, employer source code, private user logs, downloaded model weights or Python environment is included. The README discloses Codex assistance. Do not add third-party code, datasets, images or branding without checking their permission and attribution requirements.
