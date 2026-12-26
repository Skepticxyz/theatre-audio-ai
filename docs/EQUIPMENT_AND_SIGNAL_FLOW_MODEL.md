# Equipment Capability and Signal-Flow Model

## Purpose

This module is the deterministic foundation for equipment-aware recommendations and routing checks. It describes equipment from verified documentation; it does not discover, connect to, or control physical devices.

## Profile fields

Each EquipmentProfile identifies the exact manufacturer, model, hardware revision, firmware, documentation revision, and verification status. It records:
- ports and their direction, transport, connector, channel count, sample rates, bit depths and protocol;
- EQ-band/filter capabilities and numeric limits;
- optional features/licences;
- documented control interfaces, supported firmware and read/write capability.

A profile marked verified must include source URLs and a manual revision. Missing data should remain explicitly unknown; never fill a value from a related model or product family.

Any control interface that supports writes must require operator approval. This model is descriptive only; it does not implement transport or commands.

## Signal-flow graph

A graph contains equipment profiles and directed connections from an equipment output to another equipment input. Validation checks device/port existence, port direction, channel capacity, declared transport and sample-rate compatibility. A converter should be represented as its own device rather than silently accepting incompatible endpoints.

Cycles are warnings, not automatic errors. Some routing loops may be intentional, but every detected cycle should be reviewed by an engineer.

## Supabase mapping

The existing public.equipment table can store profile identity in manufacturer, model, and category; structured capabilities in specifications; provenance in source_urls; and confidence in verification_status and notes. This implementation does not write to the live database or change its schema. GitHub migrations remain the schema source of truth.

## Validation

Run:

    python -m unittest tests.test_equipment

The repository CI workflow should execute this test module on pull requests. The model has not been tested against a live console, DSP or network.
