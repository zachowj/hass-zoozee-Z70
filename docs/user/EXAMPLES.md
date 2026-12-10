# Examples

Automations and dashboard cards for the zoozee Z70. The entity IDs below are the defaults; if you renamed the device
or an entity, use your own.

## Automations

### Clean when everyone leaves

Starts a clean when the last person leaves home, if the robot is on its dock.

```yaml
alias: Clean when everyone leaves
triggers:
  - trigger: state
    entity_id: zone.home
    to: "0"
conditions:
  - condition: state
    entity_id: vacuum.zoozee_z70
    state: docked
actions:
  - action: vacuum.start
    target:
      entity_id: vacuum.zoozee_z70
```

### Send the robot home when someone arrives

```yaml
alias: Send the robot home when someone arrives
triggers:
  - trigger: numeric_state
    entity_id: zone.home
    above: 0
conditions:
  - condition: state
    entity_id: vacuum.zoozee_z70
    state: cleaning
actions:
  - action: vacuum.return_to_base
    target:
      entity_id: vacuum.zoozee_z70
```

### Notify when a clean finishes, with the map

Sends the cleaning time, the area and a picture of the map when the robot gets back to its dock after cleaning.
Replace `notify.mobile_app_your_phone` with your own notification action. The picture works in the Home Assistant
Companion app.

```yaml
alias: Notify when the robot finishes cleaning
triggers:
  - trigger: state
    entity_id: vacuum.zoozee_z70
    from: returning
    to: docked
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: Cleaning finished
      message: >-
        Cleaned {{ states('sensor.zoozee_z70_cleaned_area') }} m² in
        {{ states('sensor.zoozee_z70_cleaning_time') | round(0) }} minutes.
      data:
        image: "{{ state_attr('image.zoozee_z70_map', 'entity_picture') }}"
```

### Clean on weekday mornings

```yaml
alias: Clean on weekday mornings
triggers:
  - trigger: time
    at: "10:00:00"
conditions:
  - condition: time
    weekday: [mon, tue, wed, thu, fri]
  - condition: state
    entity_id: vacuum.zoozee_z70
    state: docked
  - condition: numeric_state
    entity_id: sensor.zoozee_z70_battery
    above: 50
actions:
  - action: vacuum.start
    target:
      entity_id: vacuum.zoozee_z70
```

### Clean the kitchen after dinner

Cleans one area of your home. Map the vacuum's rooms to areas first: see [Cleaning
rooms](CONFIGURATION.md#cleaning-rooms).

```yaml
alias: Clean the kitchen after dinner
triggers:
  - trigger: time
    at: "20:00:00"
conditions:
  - condition: state
    entity_id: vacuum.zoozee_z70
    state: docked
actions:
  - action: vacuum.clean_area
    target:
      entity_id: vacuum.zoozee_z70
    data:
      cleaning_area_id: kitchen
```

### Drive to a spot to empty the dust bin

Sends the robot to a fixed place, such as next to the trash can. Find the coordinates as described in [`zoozee.go_to`](CONFIGURATION.md#zoozeego_to).

```yaml
alias: Robot to the trash can
sequence:
  - action: zoozee.go_to
    target:
      entity_id: vacuum.zoozee_z70
    data:
      x: 1.25
      y: -0.5
```

This one is a script, so you can run it from a dashboard button.

## Dashboard cards

### Vacuum controls

```yaml
type: tile
entity: vacuum.zoozee_z70
features:
  - type: vacuum-commands
    commands:
      - start_pause
      - stop
      - return_home
      - locate
features_position: bottom
```

### Live map

```yaml
type: picture-entity
entity: image.zoozee_z70_map
show_name: false
show_state: false
```

### Robot at a glance

```yaml
type: entities
title: Zoozee Z70
entities:
  - entity: sensor.zoozee_z70_status
  - entity: sensor.zoozee_z70_battery
  - entity: binary_sensor.zoozee_z70_charging
  - entity: sensor.zoozee_z70_cleaning_time
  - entity: sensor.zoozee_z70_cleaned_area
  - entity: binary_sensor.zoozee_z70_water_tank
```

## Related documentation

- [Getting started](GETTING_STARTED.md)
- [Configuration reference](CONFIGURATION.md)
