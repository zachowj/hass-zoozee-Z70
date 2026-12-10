---
id: 20261210-own-mqtt-connection-with-aiomqtt
status: accepted
---

# Connect to the robot's own broker with aiomqtt, not through Home Assistant's MQTT integration

## Context

The Z70's cloud is gone. The only way left to control it is the MQTT broker that runs on the robot itself (port
19883, a fixed login), which the mobile app used. Home Assistant has an MQTT integration, but it connects to one
broker, the user's own, and the robot does not bridge to another broker. No PyPI library speaks this protocol.

## Decision

The integration opens its own connection to the robot's broker with `aiomqtt`, in `api/client.py`, and writes the
protocol layer (`api/protocol.py`) itself. `aiomqtt` is asyncio-native, maintained and wraps `paho-mqtt`, so there is
no thread or callback bridge to write, and the protocol is small enough to own.

## Considered options

**Home Assistant's MQTT integration.** It would need the user to point Home Assistant's single MQTT connection at the
robot, giving up their real broker, or to run a bridge between the two. Both are setup burdens nobody should need for
one vacuum.

**`paho-mqtt` directly.** It is callback-based and runs its own network thread. Bridging that into the event loop is
the code `aiomqtt` already is.

## Consequences

- `aiomqtt` is a runtime requirement in `manifest.json` and `requirements.txt`.
- The client owns reconnecting, and gives every connection a random client identifier so it never disconnects the app
  or another controller that is connected at the same time.
- Each robot is one config entry with one broker connection, and its unique ID is the MAC the robot reports.
