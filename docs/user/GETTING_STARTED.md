# Getting started with zoozee Z70 robot vacuum

This guide walks you through installing the integration, adding your robot, fixing the common problems and removing
it again.

## Prerequisites

- Home Assistant 2026.12 or newer.
- A zoozee Z70 connected to your Wi-Fi network. If it is not connected yet, it must have been set up with the zoozee
  app before the service closed; this integration cannot connect a robot to Wi-Fi.
- **A fixed IP address for the robot.** Reserve one for it in your router's DHCP settings. The integration connects
  to the address you enter; if the robot gets a new one, you have to update it (see [Change the IP
  address](#change-the-ip-address)).
- Home Assistant able to reach the robot on TCP port 19883. If they are on different networks or VLANs, allow that
  port between them.

You do not need the zoozee app, a zoozee account or an MQTT broker of your own. The robot runs its own broker, and the
integration connects to it directly. It does not use Home Assistant's MQTT integration.

## Installation

### Via the Marketplace (recommended)

1. Go to **Settings** > **Marketplace**.
2. Search for **zoozee Z70 robot vacuum** and open it.
3. Select **Download**. The integration loads right away, without a restart.

### Manual installation

1. Download `zoozee.zip` from the [latest release](https://github.com/zachowj/hass-zoozee-Z70/releases).
2. Unpack it into a new folder `custom_components/zoozee/` in your Home Assistant configuration directory.
3. Restart Home Assistant.

## Add the robot

1. Go to **Settings** > **Devices & services**.
2. Select **Add integration** and search for **zoozee Z70 robot vacuum**.
3. Enter the robot's IP address as **Host**.
4. Leave **Broker connection** as it is. Its defaults are the same on every Z70.
5. Select **Submit**.

The integration connects, listens for the robot's device ID, then reads the robot's MAC address, which identifies the
robot from then on. This takes a few seconds, and up to 30 seconds when the robot is quiet.

### If you are asked for the device ID

The robot names its device ID in every report it sends. When no report arrives within 30 seconds, the integration
asks for the ID instead:

- Try again first: close the dialog and add the integration again.
- Or enter the ID yourself. It is the UUID in the robot's MQTT topics, `device/<device ID>/app`. An MQTT client such
  as MQTT Explorer, connected to the robot on port 19883 with the username and password from the **Broker
  connection** section, shows it.

## What gets created

One device, **Zoozee Z70**, with these entities:

| Entity                                   | What it shows                                                                      |
| ---------------------------------------- | ---------------------------------------------------------------------------------- |
| The vacuum                               | Start, pause, stop, return to dock, locate, spot clean and fan speed               |
| Map                                      | The robot's map, with rooms, virtual walls, the last trail, the dock and the robot |
| Battery                                  | Charge level                                                                       |
| Status                                   | What the robot is doing, in detail                                                 |
| Cleaning time                            | Duration of the current or last clean                                              |
| Cleaned area                             | Area of the current or last clean                                                  |
| Charging                                 | Whether the battery is charging                                                    |
| Water tank                               | Whether the water tank is fitted                                                   |
| Child lock                               | Locks the buttons on the robot                                                     |
| Do not disturb                           | Turns the robot's do-not-disturb period on or off                                  |
| Do not disturb start, Do not disturb end | When the do-not-disturb period starts and ends                                     |
| Carpet boost                             | Raises suction on carpet                                                           |
| Volume                                   | The robot's voice volume                                                           |
| IP address                               | The robot's IP address (diagnostic, disabled by default)                           |
| Wi-Fi network                            | The network the robot is on (diagnostic, disabled by default)                      |
| Board temperature                        | The temperature of the robot's main board (diagnostic, disabled by default)        |

To turn on a disabled entity, open it from the device page, select the settings icon and turn on **Enabled**.

Every entity and its values: [Configuration reference](CONFIGURATION.md).

## First steps

- Add the vacuum to a dashboard. The **Tile** card shows its state and buttons.
- Add the **Map** entity with a **Picture entity** card.
- Try the [examples](EXAMPLES.md).

## Change the IP address

When the robot gets a new IP address:

1. Go to **Settings** > **Devices & services** > **zoozee Z70 robot vacuum**.
2. Open the three-dot menu of the entry and select **Reconfigure**.
3. Enter the new address and select **Submit**.

If the address belongs to another robot, the change is refused, so one robot's history never moves to another.

## Troubleshooting

### "Unable to connect to the robot's MQTT broker"

- Check the IP address: the robot's address is in your router's list of connected devices.
- Make sure the robot is on and connected to Wi-Fi.
- Check that Home Assistant can reach port 19883 on the robot. Firewalls between networks or VLANs often block it.

### "The broker rejected the username or password"

The **Broker connection** fields were changed. Restore the defaults: port `19883`, username `Lambot`, password
`lambot123`.

### Entities are unavailable

The integration lost its connection to the robot, or the robot stopped answering for several minutes. It
reconnects by itself and the entities come back when the robot answers again. If they stay unavailable:

- Check that the robot is on and in Wi-Fi range.
- Check that its IP address has not changed. If it has, [change the IP address](#change-the-ip-address).

### The map is empty or out of date

The robot sends its whole map when the integration starts and again after each clean; while it cleans, it sends the
area around it. A robot that has never finished a clean has no map yet.

### Commands do nothing

Commands go out at once, but the robot reports its new state about 6 seconds later. If nothing changes after that,
check the robot itself: the integration does not report errors such as a stuck brush or a lifted robot yet.

### Debug logging

1. Go to **Settings** > **Devices & services** > **zoozee Z70 robot vacuum**.
2. Select **Enable debug logging**.
3. Reproduce the problem.
4. Select **Disable debug logging**. Your browser downloads the log.

### Diagnostics

1. Go to **Settings** > **Devices & services** > **zoozee Z70 robot vacuum**.
2. Open the three-dot menu of the entry and select **Download diagnostics**.

The file leaves out the robot's address, device ID, MAC address, Wi-Fi network and the broker login. Maps, the
virtual walls and the trail are reduced to their size, because they show the layout of your home. Attach the file when you report a problem.

## Remove the integration

1. Go to **Settings** > **Devices & services** > **zoozee Z70 robot vacuum**.
2. Open the three-dot menu of the entry and select **Delete**.

This removes the device and its entities from Home Assistant. Nothing is changed on the robot, and it keeps its map.
If you installed through the Marketplace, uninstall the integration there as well; if you installed manually, delete
the `custom_components/zoozee/` folder and restart Home Assistant.

## Support

- [Report a problem or ask a question](https://github.com/zachowj/hass-zoozee-Z70/issues)
- [Configuration reference](CONFIGURATION.md)
- [Examples](EXAMPLES.md)
