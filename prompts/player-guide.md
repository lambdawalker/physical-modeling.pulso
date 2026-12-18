# Write the guide a musician can play

Read [shared rules](shared.md). Use the built product and the supported delivery channel as evidence. Write for the player first. Keep the developer build recipe and the precise agent contract easy to find separately.

Reproduce the [Pulso product example](../docs/instruments.md) using the factory kit. Verify numeric notes, letter shortcuts, selector boundaries, stop behavior and room routing against the shipped build. Link to the product's current repository, give a fallback for a host that captures typing and use the actual package names.

## First minute

1. Start with the instrument's purpose and one useful sound. Show a real screenshot with the selected part visible and a short, user-triggered audio example.
2. Give the right installer or portable archive for each supported system. Name the application, plug-in format, scan folder, host rescan, any signature restrictions and the first troubleshooting check. Link a real download or explain how to obtain the CI artifact.
3. Tell the player which patch to choose, the first MIDI note number, a keyboard or pointer equivalent, and how to stop or damp the sound. Then ask them to change one control while repeating a specific gesture. Describe the difference to listen for.
4. Provide a short phrase, its tempo and a way to stop it. Document transport fallback and any note-off exception. In a DAW, explain that the editor may not receive letter keys.
5. Show how to save, restore, reset and find user files. State overwrite behavior. Include kit and MIDI compatibility instructions for returning players.

## Reference and evidence

- Maintain maps of actions, controllers, units, ranges, scopes and modes. Generate tables from the product's definitions where useful. Check prose, diagrams, exported files and shortcuts against current behavior. Keep historical guides labeled.
- Describe each profile with a playing cue and its evidence level. Separate measured, estimated and imagined properties. Include reference sources and the limitations of comparisons.
- Publish short synthetic renders from a recorded recipe. Label A/B order, time offsets, version, gesture, velocity and gain matching. Supply a direct file link and playback controls without autoplay. Use shareable MIDI and examples the player can reconstruct.
- Capture the running editor with repeatable settings, revision, resolution and display scale. Include meaningful alternative text. Label prototypes and approximations. Verify narrow mobile and desktop layouts, keyboard navigation, platform selectors, playback, valid relative URLs, successful build and live deployment when authorized.
- Document how agents and contributors can reproduce the build, smoke test, audio comparison, screenshots and release checks. Keep credentials and nonredistributable inputs outside documentation and build artifacts.

Deliver an offline quick-start with the package where practical. Have someone or an automated host replay the published steps on a clean install. Report which guide paths were exercised. Link to [distribution](distribution.md) for the release boundary.
