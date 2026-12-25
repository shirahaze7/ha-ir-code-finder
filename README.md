# IR Code Finder

A Home Assistant custom integration that helps you find which infrared code
controls your device, even when you have lost the original remote.

It fetches the community code library from
[SmartIR](https://github.com/smartHomeHub/SmartIR) (all categories:
climate, fan, light, media_player) and lets you test-send each candidate
code through your Broadlink remote (e.g. RM4 Pro) from a sidebar panel.
Watch the device, find the code it reacts to, then use that `device_code`
in your [SmartIR](https://github.com/smartHomeHub/SmartIR) configuration.

## Features

- Sidebar panel "IR Code Finder" (admin only)
- All SmartIR categories: climate (air conditioners), fan, light,
  media_player (TVs and similar)
- Filter candidates by manufacturer or model name
- One-click test transmission of a representative command (on/off, ...)
- Detail view to test every command of a candidate individually
- Shows a ready-to-paste SmartIR configuration snippet for the matching code

## Requirements

- Home Assistant with a Broadlink universal remote configured
  (a `remote.*` entity, e.g. RM4 Pro / RM mini)
- Internet access from Home Assistant (candidate codes are fetched from
  GitHub at runtime and cached in memory)

## Installation

### HACS (custom repository)

1. In HACS, add this repository as a custom repository (category:
   Integration).
2. Install "IR Code Finder".
3. Restart Home Assistant.

### Manual

Copy `custom_components/ir_code_finder` into your Home Assistant
`config/custom_components/` directory and restart Home Assistant.

## Setup

1. Go to **Settings → Devices & services → Add integration** and search for
   **IR Code Finder**.
2. Select your Broadlink remote entity.
3. Open **IR Code Finder** in the sidebar.

## Usage

1. Pick a category (for example, light for a ceiling light).
2. Optionally filter by manufacturer/model if you have a guess.
3. Press **Test send** on a candidate and watch whether the device reacts.
4. If it reacts, open the detail view to verify other commands, then copy
   the `device_code` into your SmartIR configuration, for example:

```yaml
light:
  - platform: smartir
    name: Ceiling Light
    device_code: 1000
    controller_data: remote.rm4_pro
```

## Notes

- Test transmissions really emit IR signals. Make sure nobody is relying
  on the device state while you search (air conditioners will turn on/off,
  TVs may change volume, and so on).
- Only Base64-encoded Broadlink codes from the SmartIR library are sent.
- This integration does not learn codes; for learning, use the Broadlink
  integration's `remote.learn_command` action.

## License

MIT. See [LICENSE](LICENSE).

Candidate IR codes are provided by the
[SmartIR](https://github.com/smartHomeHub/SmartIR) project and its
contributors; this project only fetches and test-sends them.
