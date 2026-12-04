# Specification references

This document is the catalog of specification references cited by requirements.
Each entry cites the specification section that a requirement set traces back to.

## SPEC-001: Smart Thermostat Controller — system specification

Source: `models/system.yaml` (system: SmartThermostat, version 1.0.0).

The Smart Thermostat Controller system specification defines the functional and
interface behaviour of the thermostat controller: temperature setpoint
tracking, setpoint range validation, sensor-to-controller interface, heater
actuation, safety monitoring, REST API exposure, authentication, and logging.
Requirements SHALL cite this specification through `spec_refs: [SPEC-001]`.
