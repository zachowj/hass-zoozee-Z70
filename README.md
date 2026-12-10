# zoozee Z70 robot vacuum

<!-- ha-marketplace:exclude-start -->

[![GitHub Release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]](LICENSE)

![Project Maintenance][maintenance-shield]
[![Checks][checks-shield]][checks]

<!-- ha-marketplace:exclude-end -->

<!-- ha-marketplace:exclude-start -->

**✨ Develop in the cloud:** Want to contribute or customize this integration? Open it directly in GitHub Codespaces - no local setup required!

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/zachowj/hass-zoozee-Z70?quickstart=1)

<!-- ha-marketplace:exclude-end -->

Control a zoozee Z70 robot vacuum from Home Assistant, entirely on your local network.

zoozee no longer runs its cloud service, but every Z70 still runs a small MQTT broker of its own, which the zoozee app
used to talk to. This integration connects to that broker directly: no cloud account, no app and no MQTT broker of your
own are needed.

## Supported devices

- **zoozee Z70** robot vacuum.

Other zoozee or Lambot models may speak the same protocol, but only the Z70 has been tried.

## What you can do

- **Start, pause, stop and send the robot home**, and play its locate sound.
- **Set the suction level**: quiet, normal, high or max.
- **Clean selected rooms**, or the regions you drew in the app, from Home Assistant's area controls or with
  `vacuum.clean_area`.
- **Spot clean** where the robot is standing, or **drive it to a point** on its map with the `zoozee.go_to` action.
- **See the map** the robot has built, with its rooms in different colors, its virtual walls, the trail of the last clean,
  the dock and where the robot is now. The map updates while the robot cleans.
- **Change its settings**: child lock, do not disturb with its start and end times, carpet boost and voice volume.
- **Follow what it is doing**: battery level, a detailed status (29 states, such as cleaning, returning to dock and charging),
  the time and area of the current clean, whether it is charging and whether the water tank is fitted.

The robot tells Home Assistant about most changes as they happen, so states update within seconds.

**This integration sets up the following platforms:**

| Platform        | Entities                                                                                                                        |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `vacuum`        | The robot: start, pause, stop, return to dock, locate, spot clean, fan speed, clean by area                                     |
| `image`         | Map                                                                                                                             |
| `sensor`        | Battery, Status, Cleaning time, Cleaned area; IP address, Wi-Fi network and board temperature (diagnostic, disabled by default) |
| `binary_sensor` | Charging, Water tank                                                                                                            |
| `switch`        | Child lock, Do not disturb, Carpet boost                                                                                        |
| `number`        | Volume                                                                                                                          |
| `time`          | Do not disturb start, Do not disturb end                                                                                        |

The full list, with what each value means: [Configuration reference](docs/user/CONFIGURATION.md).

## Use cases

- Start a clean when everyone has left the house, and send the robot home when someone arrives.
- Get a notification when a clean finishes, with the map attached.
- Show the live map on a wall tablet.
- Send the robot to a fixed spot, such as the trash can, so it is easy to empty.

Automation and dashboard examples: [Examples](docs/user/EXAMPLES.md).

## Quick start

**Prerequisites:**

- Home Assistant 2026.12 or newer, which has the Marketplace built in (**Settings** > **Marketplace**).
- The Z70 on your Wi-Fi network, with a fixed IP address reserved for it in your router.
- Home Assistant able to reach the robot on TCP port 19883.

### Install

In the Marketplace, open this repository and select **Download**. It loads right away, without a restart.

<!-- ha-marketplace:exclude-start -->

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=zachowj&repository=hass-zoozee-Z70&category=integration)

An installation made through HACS earlier carries over to the Marketplace on its own.

<details>
<summary><strong>Manual installation</strong></summary>

1. Download `zoozee.zip` from the [latest release][releases].
2. Unpack it into a new folder `custom_components/zoozee/` in your Home Assistant configuration directory; its files
   are at the root of the archive.
3. Restart Home Assistant.

</details>
<!-- ha-marketplace:exclude-end -->

### Add the robot

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=zoozee)

Or go to **Settings** > **Devices & services**, select **Add integration** and search for **zoozee Z70 robot vacuum**.

1. Enter the robot's IP address as **Host**.
2. Select **Submit**. The integration finds the robot's device ID by itself.

That is all most people need. Every setting, and what to do when the device ID is not found:
[Getting started](docs/user/GETTING_STARTED.md).

## Known limitations

- **Rooms have numbers, not names.** The robot stores no names for its rooms, so they appear as Room 1, Room 2 and so
  on; the map shows which number is which room. Regions keep the names given in the app.
- **Rooms and regions cannot be cleaned together** in one request.
- **Mop mode cannot be changed yet.** Its command has not been worked out.
- **No error reports yet.** When the robot gets stuck or a brush jams, Home Assistant does not show it.
- **No-go zones** are not drawn on the map, and virtual walls can only be changed in the app.
- **The robot's map coordinates** are needed for `zoozee.go_to`; there is no point-and-click picker.
- **One robot per IP address.** Several robots work, each set up on its own.

## Troubleshooting

The common problems, debug logging and diagnostics: [Getting started › Troubleshooting](docs/user/GETTING_STARTED.md#troubleshooting).

## Documentation

- [Getting started](docs/user/GETTING_STARTED.md): installation, setup, troubleshooting and removal
- [Configuration reference](docs/user/CONFIGURATION.md): setup fields, entities, actions and how data updates
- [Examples](docs/user/EXAMPLES.md): automations and dashboard cards

<!-- ha-marketplace:exclude-start -->

## 🤝 Contributing

Contributions are welcome! Please open an issue or pull request if you have suggestions or improvements.

You have three options to set up a development environment — expand below for full details.

<details>
<summary><strong>Development Setup</strong></summary>

Options 1 and 2 provide the same fully-configured dev container with Home Assistant, Python 3.14, Node.js LTS, and all necessary tools; they differ only in where it runs. Option 3 sets up the checkout without a container.

### Option 1: GitHub Codespaces (Recommended) ☁️

Develop directly in your browser without installing anything locally!

1. Click the green **"Code"** button in this repository
2. Switch to the **"Codespaces"** tab
3. Click **"Create codespace on main"**
4. **Wait for setup** (2-3 minutes first time) — everything installs automatically
5. **Create a branch** before you change anything, because the codespace starts on `main`: `git switch -c fix/short-description`

> [!TIP]
> Codespaces gives you **60 hours/month free** for personal accounts. When you start Home Assistant (`script/develop`), port 8123 forwards automatically.

### Option 2: Local Development with VS Code 💻

#### Prerequisites

You'll need these installed locally:

- **A Docker-compatible container engine** — see options by platform:

  | Option                                                                                                                   | 🍎 macOS | 🐧 Linux | 🪟 Windows | Notes                                                                                                                                                                                                                                     |
  | ------------------------------------------------------------------------------------------------------------------------ | :------: | :------: | :--------: | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
  | [Docker Desktop](https://www.docker.com/products/docker-desktop/)                                                        |    ✅    |    ✅    |     ✅     | **Easiest starting point for all platforms.** GUI-based, well-documented, one installer. Uses WSL2 as default backend on Windows (Hyper-V also available). Installation requires admin rights; daily use does not. Free for personal use. |
  | [OrbStack](https://orbstack.dev/) ⭐                                                                                     |    ✅    |    —     |     —      | **Recommended for macOS** once Docker Desktop feels slow. Starts in ~2s, much lighter on RAM/CPU, full Docker API compatibility. Free for personal use.                                                                                   |
  | [Docker CE](https://docs.docker.com/engine/install/) (native) ⭐                                                         |    —     |    ✅    |     —      | **Recommended for Linux.** Install directly via your package manager — no VM, no GUI, no overhead. Free.                                                                                                                                  |
  | [WSL2](https://learn.microsoft.com/windows/wsl/install) + [Docker CE](https://docs.docker.com/engine/install/ubuntu/) ⭐ |    —     |    —     |     ✅     | **Recommended for Windows** once you're comfortable with WSL2. Docker runs natively inside WSL2 — no GUI overhead. Requires one-time WSL2 setup. Free.                                                                                    |
  | [Rancher Desktop](https://rancherdesktop.io/)                                                                            |    ✅    |    ✅    |     ✅     | Open source by SUSE. GUI-based, uses WSL2 on Windows. Good alternative to Docker Desktop. Free.                                                                                                                                           |
  | [Colima](https://github.com/abiosoft/colima)                                                                             |    ✅    |    ✅    |     —      | CLI-only, very lightweight. Good for terminal-focused workflows. Free.                                                                                                                                                                    |

- **VS Code** with the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
- **Git** — macOS and Linux usually have it already; see below if not, or to get a newer version:
  - **🍎 macOS:** The system Git (`xcode-select --install`) works fine. Recommended: `brew install git` ([Homebrew](https://brew.sh/)) for a current version.
  - **🐧 Linux:** Usually pre-installed. If not: `sudo apt install git` (or your distro's equivalent).
  - **🪟 Windows + WSL2 ⭐:** Install Git _inside WSL2_ with `sudo apt install git`. Git on Windows itself is not needed — VS Code clones and operates entirely within WSL2.
  - **🪟 Windows + Docker Desktop:** Install via `winget install Git.Git` or download [Git for Windows](https://git-scm.com/download/win).
- **Hardware** — the devcontainer runs a full Home Assistant instance including Python tooling:

  |          | Minimum    | Recommended                           |
  | -------- | ---------- | ------------------------------------- |
  | **RAM**  | 8 GB       | 16 GB or more                         |
  | **CPU**  | 4 cores    | 8 cores or more                       |
  | **Disk** | 10 GB free | 20 GB free (SSD strongly recommended) |

> [!TIP]
> **Not sure which Docker option to pick?** Start with [Docker Desktop](https://www.docker.com/products/docker-desktop/) — it works on all platforms, has a GUI, and needs no extra setup. The ⭐ options are faster alternatives once you're comfortable. macOS and Linux offer the best devcontainer experience — containers run with no extra VM layer and file I/O is fast. Windows works well too; this integration uses named container volumes (files live inside WSL2, not on the Windows drive) to keep performance acceptable.

> [!NOTE]
> **New to Dev Containers?** See the [VS Code Dev Containers documentation](https://code.visualstudio.com/docs/devcontainers/containers#_system-requirements) for system requirements and how to install the extension. **Once the extension is installed, you're done** — this repository already ships a complete devcontainer configuration. You don't need to follow the rest of the VS Code guide; the setup steps below are all that's needed.

#### Setup Steps

1. **Clone in a Dev Container:**

   **🍎 macOS / 🐧 Linux:** Clone the repository and open the folder in VS Code → click **"Reopen in Container"** when prompted (or `F1` → **"Dev Containers: Reopen in Container"**).

   **🪟 Windows:** In VS Code, press `F1` → **"Dev Containers: Clone Repository in Named Container Volume..."** and enter the repository URL. This keeps files inside WSL2 for best I/O performance.

2. Wait for the container to build (2-3 minutes first time)

3. **Create a branch** for your change: `git switch -c fix/short-description`

4. **Start developing**:

   ```bash
   script/develop  # Home Assistant runs at http://localhost:8123
   ```

### Option 3: Without a Dev Container 🧑‍💻

Claude Code, Codex, OpenCode or GitHub Copilot can work on the repository directly — on your machine or in their
cloud environments. When a session starts, the agent's hook prepares the checkout: in a Claude Code cloud session it
installs everything by itself, and Codex cloud picks up the install command from `AGENTS.md`. Nothing has to be
configured in the cloud environment.

On your own machine, the scripts need bash 4.4 or newer (on macOS: `brew install bash`). Install
[mise](https://mise.jdx.dev/getting-started.html), which provides [uv](https://docs.astral.sh/uv/) and the other tools in
their pinned versions; without mise you have to install them yourself, and the setup stops when uv is missing. Then run:

```bash
script/setup/bootstrap  # Python, the tools from mise.toml, Home Assistant and the test dependencies
script/develop          # Home Assistant runs at http://localhost:8123
```

</details>
<!-- ha-marketplace:exclude-end -->

---

## 🤖 AI-Assisted Development

> [!NOTE]
> **Transparency Notice:** This integration was developed with assistance from AI coding agents. AI assistance by
> itself neither guarantees nor rules out software quality. See [`AI_POLICY.md`](AI_POLICY.md).
>
> - **AI assistance:** predominant — Claude wrote most of the code, from the maintainer's protocol notes and captures
> - **Human review:** [maintainer to state: complete / partial / spot-checked / not performed]
> - **Automated tests:** a pytest suite covering the protocol, MQTT client, coordinator, config flow, every entity, the
>   map decoder and renderer, and diagnostics, run against a simulated robot
> - **Real-device testing:** one Z70, on firmware 4.0.0: setup with device ID detection; start, pause, resume, return
>   to dock, locate and fan speed; and the map during a live clean
> - **Work behind it:** the protocol was worked out from the maintainer's captures of the zoozee app and robot
> - **Maturity and known limitations:** experimental, before 1.0; see [Known limitations](#known-limitations)
>
> If you encounter unexpected behavior, please [open an issue](../../issues) on GitHub.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

**Made with ❤️ by [@zachowj][user_profile]**

---

[checks]: https://github.com/zachowj/hass-zoozee-Z70/actions/workflows/lint.yml
[checks-shield]: https://img.shields.io/github/actions/workflow/status/zachowj/hass-zoozee-Z70/lint.yml?branch=main&label=checks&style=for-the-badge
[commits-shield]: https://img.shields.io/github/commit-activity/y/zachowj/hass-zoozee-Z70.svg?style=for-the-badge
[commits]: https://github.com/zachowj/hass-zoozee-Z70/commits/main
[license-shield]: https://img.shields.io/github/license/zachowj/hass-zoozee-Z70.svg?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/maintainer-%40zachowj-blue.svg?style=for-the-badge
[releases-shield]: https://img.shields.io/github/release/zachowj/hass-zoozee-Z70.svg?style=for-the-badge
[releases]: https://github.com/zachowj/hass-zoozee-Z70/releases
[user_profile]: https://github.com/zachowj
