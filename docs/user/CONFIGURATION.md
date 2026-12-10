# Configuration reference

Everything you can set, every entity the integration creates, its actions, and how it keeps its data up to date.

## Setup fields

| Field         | Required | Default     | Description                                                |
| ------------- | -------- | ----------- | ---------------------------------------------------------- |
| **Host**      | Yes      | —           | The robot's IP address or hostname.                        |
| **Port**      | No       | `19883`     | The port of the robot's MQTT broker.                       |
| **Username**  | No       | `Lambot`    | The broker's username.                                     |
| **Password**  | No       | `lambot123` | The broker's password.                                     |
| **Device ID** | Rarely   | —           | Asked for only when the robot does not announce it itself. |

**Port**, **Username** and **Password** are in the collapsed **Broker connection** section. The robot's firmware sets
them, and they are the same on every Z70, so leave them as they are.

There are no options to change after setup. To change the host, use **Reconfigure**: see [Getting started › Change
the IP address](GETTING_STARTED.md#change-the-ip-address).

## Entities

All entities belong to one device, **Zoozee Z70**, which also shows the robot's firmware version.

### Vacuum

The robot itself, named after the device.

| Control        | What it does                                                     |
| -------------- | ---------------------------------------------------------------- |
| Start          | Starts a full clean, or resumes a paused one.                    |
| Pause          | Pauses the current task.                                         |
| Stop           | Stops the current task.                                          |
| Return to dock | Sends the robot to its dock.                                     |
| Locate         | Makes the robot announce itself.                                 |
| Clean spot     | Cleans a small area around the spot where the robot is now.      |
| Clean areas    | Cleans rooms or regions; see [Cleaning rooms](#cleaning-rooms).  |
| Fan speed      | Suction level: `quiet`, `normal`, `high` or `max`.               |
| Send command   | Sends a raw protocol command; see [Send command](#send-command). |

Its state is one of Home Assistant's vacuum states, derived from the robot's detailed status:

| Vacuum state | Robot statuses                                                                   |
| ------------ | -------------------------------------------------------------------------------- |
| Docked       | Charging, Fully charged, Charging to resume cleaning                             |
| Returning    | Returning to charge, Returning to dock                                           |
| Cleaning     | Any cleaning, spot, region, room, drawn area, edge or exploring task, and Moving |
| Paused       | Any of those tasks paused, and Return to dock paused                             |
| Idle         | Everything else, such as Idle, Relocating and Updating firmware                  |

The **Status** sensor shows the detailed status.

### Map

An image of the map the robot has built:

- Floor in a different color for each room, with the room's number in the middle; walls in dark gray, unexplored
  space transparent.
- Virtual walls, the lines the robot will not cross, in dark red.
- The trail of the current clean, or of the last one, in white.
- The route the robot is about to drive, such as its way back to the dock, as a thin dark line.
- The dock as a green square, the robot as a red circle with a line showing the direction it faces.

North on the robot's map is up. The image changes when the map, the virtual walls, the trail or the route changes, or when the robot
moves more than 10 cm. Its state is the time the image last changed.

### Sensors

| Sensor            | Unit | Description                                                                         |
| ----------------- | ---- | ----------------------------------------------------------------------------------- |
| Battery           | %    | Charge level.                                                                       |
| Status            | —    | What the robot is doing, as one of the 29 statuses below.                           |
| Cleaning time     | min  | Duration of the current clean, or the last one. Starts again at each clean.         |
| Cleaned area      | m²   | Area covered in the current clean, or the last one. Starts again at each clean.     |
| IP address        | —    | The robot's IP address. Diagnostic, disabled by default.                            |
| Wi-Fi network     | —    | The name of the network the robot is connected to. Diagnostic, disabled by default. |
| Board temperature | °C   | The temperature of the robot's main board. Diagnostic, disabled by default.         |

**Status** values: Idle, Charging, Fully charged, Charging to resume cleaning, Returning to charge, Returning to dock,
Cleaning, Cleaning paused, Relocating, Moving, Unknown, Spot cleaning, Spot cleaning paused, Return to dock paused,
Cleaning region, Region cleaning paused, Cleaning drawn area, Drawn area cleaning paused, Cleaning rooms, Room
cleaning paused, Exploring, Exploring paused, Edge cleaning, Edge cleaning paused, Online, Offline, Updating firmware,
Updating voice pack and Connecting.

Some of these come from features this integration cannot start yet, such as edge cleaning or drawn areas; they still
show when a clean of that kind runs.

### Binary sensors

| Binary sensor | On when                   |
| ------------- | ------------------------- |
| Charging      | The battery is charging.  |
| Water tank    | The water tank is fitted. |

### Settings

These change settings on the robot, the same ones the zoozee app changes. They show what the robot reports, so a
change made in the app shows up here too.

| Entity               | Type   | Description                                        |
| -------------------- | ------ | -------------------------------------------------- |
| Child lock           | Switch | Locks the buttons on the robot.                    |
| Do not disturb       | Switch | Turns the robot's do-not-disturb period on or off. |
| Do not disturb start | Time   | When the do-not-disturb period starts.             |
| Do not disturb end   | Time   | When the do-not-disturb period ends.               |
| Carpet boost         | Switch | Raises suction when the robot is on carpet.        |
| Volume               | Number | The robot's voice volume, 0 to 100%.               |

Changing one end of the do-not-disturb period keeps the other end and whether the period is on. Until the robot has
reported its do-not-disturb setting, changing it is refused, so the robot's own times are never overwritten.

## Cleaning rooms

The robot offers two kinds of areas, which Home Assistant calls segments:

- **Rooms**, the partitions the robot made when it mapped your home. The robot keeps no names for them, so they are
  called Room 1, Room 2 and so on. The **Map** image shows each room's number in the middle of the room.
- **Regions**, the areas you drew in the zoozee app, with the names you gave them there.

To clean by area, map the segments to the areas of your home once:

1. Open the vacuum and select **Clean areas**.
2. Select **Configure area mapping**.
3. Choose the area for each room or region, and save.

Then select areas under **Clean areas** and **Start cleaning**, or use the `vacuum.clean_area` action. The areas are
cleaned in the order given. One request cleans either rooms or regions, not both; a request that mixes them is
refused.

When the robot's rooms or regions change, for example after it mapped your home again, Home Assistant shows a repair
asking you to map them again.

## Actions

### `zoozee.go_to`

Drives the robot to a point on its map.

| Field | Required | Description                                             |
| ----- | -------- | ------------------------------------------------------- |
| `x`   | Yes      | The point's x coordinate on the robot's map, in meters. |
| `y`   | Yes      | The point's y coordinate on the robot's map, in meters. |

The target is a `zoozee` vacuum entity.

```yaml
action: zoozee.go_to
target:
  entity_id: vacuum.zoozee_z70
data:
  x: 1.25
  y: -0.5
```

**Finding a point's coordinates:** drive or carry the robot to the spot, wait a few seconds, then [download the
diagnostics](GETTING_STARTED.md#diagnostics). The `pose` entry holds the robot's `x` and `y`. The dock is at
`dock_pose`. The map's origin and orientation are the robot's own and stay the same as long as it keeps its map.

### Send command

Home Assistant's `vacuum.send_command` action sends one raw protocol command to the robot: `command` is the command
number, `params` its payload. This is for experimenting; a wrong command can change settings or delete the robot's
map, so use it only when you know what the command does.

```yaml
action: vacuum.send_command
target:
  entity_id: vacuum.zoozee_z70
data:
  command: "56"
```

## How data updates

The integration keeps one connection open to the robot's MQTT broker.

- **The robot reports changes itself**, as they happen: status, battery, charging, position and the map around it
  while it cleans. States change within seconds.
- **It also asks for a full report** every 10 seconds while the robot is busy, and every 45 seconds while it is idle
  or docked. While it is busy, the same request fetches the newest part of the trail.
- **The whole map and the room map** are fetched when the integration starts and again when a clean ends.
- After a command, the robot reports its new state about 6 seconds later.
- When the connection drops, the integration reconnects by itself, waiting a little longer after each failed try, up
  to 30 seconds. The entities are unavailable meanwhile. They also become unavailable when the robot stops answering
  for three report intervals in a row.

## Several robots

Add the integration once for each robot. Each robot is identified by its MAC address, so adding the same robot twice
is refused, and its entities keep their history when its IP address changes.

## Diagnostic data

**Download diagnostics** gives the connection status and everything the robot has reported. It leaves out the robot's
address, device ID, MAC address, Wi-Fi network and the broker login. Maps, the virtual walls, the trail and the route are
reduced to their size, because they show the layout of your home.

## Related documentation

- [Getting started](GETTING_STARTED.md)
- [Examples](EXAMPLES.md)
