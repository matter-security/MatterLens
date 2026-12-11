# Driving the apps (mobile-mcp)

mobile-mcp taps, types, swipes and reads the screen of either phone.

## Use

- `mobile_list_available_devices` first. The emulator (owner) is listed by
  its AVD name, the physical phone (guest) by its serial. Pass the right
  device to every call.
- Start the vendor app with `mobile_launch_app` and its package name; the
  vendor notes say where features such as home sharing are.
- Read the screen with `mobile_list_elements_on_screen`; take a screenshot
  when layout or images matter, or when a label is cut off in the element
  list.
- Group a known sequence of taps and typing into `mobile_batch_commands`.
- The emulator has two names: mobile-mcp uses its AVD name, adb and Frida
  its serial (`emulator-5554`).
- Reach screens through the app's own navigation. Do not start an app's
  internal activities directly (`am start -n ...`) to skip steps: the normal
  path may do Matter work on the way (e.g. fetching certificates before the
  code entry screen) that you are meant to observe.
- Never use `mobile_clear_app_data`, `mobile_uninstall_app` or
  `mobile_install_app` on the vendor app: they sign the account out.
- Adding a Matter device: see *Adding a device to an app* in
  `virtual-device.md`.

## Evidence

Save a screenshot where the UI result matters (what a guest's screen offers,
an error the app shows), and say in the document which phone and account it
is.
