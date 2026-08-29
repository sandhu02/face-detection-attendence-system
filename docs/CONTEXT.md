# CONTEXT.md — Project Context

## Background

This is a school/university project intended for realistic deployment on campus. The implementation window is approximately one month, so the architecture must be practical and avoid unnecessary complexity.

The system will use multiple CCTV cameras at entrances to automatically detect and recognize incoming students and teachers/staff.

## Operating Environment

- 4–5 fixed entrance cameras.
- Narrow entrances.
- People are expected to face the camera.
- Face distance is a few meters.
- Around 7–10 people may appear simultaneously.
- Cameras operate during school hours.
- Central processing server operates during school hours.
- Campus LAN is the primary network.
- Internet should not be required for normal operation.

## Core User Experience

A person walks through an entrance.

```text
Camera
 -> face detected
 -> person tracked
 -> face quality checked
 -> identity recognized
 -> multiple frames confirm identity
 -> observation recorded
 -> first valid entry becomes attendance
```

The system should work without requiring people to stop or interact with the camera.

## Identity Enrollment

An administrator enters:

- Name.
- Institutional ID.
- Person type.
- Department/program where applicable.
- Multiple photos.

The system creates face embeddings from valid enrollment images.

## Recognition Philosophy

The project prioritizes avoiding false identity assignments over maximizing the number of automatically recognized people.

Therefore:

```text
uncertain -> Unknown
```

is preferable to:

```text
uncertain -> wrong person
```

Recognition should be based on:

- detector confidence,
- image quality,
- pose,
- embedding similarity,
- tracking stability,
- repeated observations over time.

## Attendance Philosophy

A camera observation is not automatically a new attendance record.

Example:

```text
Person A
  Camera 1 at 08:00
  Camera 2 at 08:02
  Camera 3 at 08:04

= three observations
= one attendance event
```

This allows complete auditability without duplicate attendance.

## Privacy/Security Context

No additional consent workflow is currently required by the project scope, but biometric information is still sensitive and must be protected through authentication, access control, network isolation, secret management, and appropriate retention.

## Development Constraints

The project has a one-month delivery target.

Therefore the team should prefer:

- proven pretrained models,
- simple deployment,
- a modular monolith over unnecessary microservices,
- PostgreSQL over introducing multiple databases,
- standard protocols,
- incremental testing,
- a single central AI server.

