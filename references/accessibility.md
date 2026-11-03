# Accessibility policy for MVP and later stages

## Save independent choices

Read the engineering profile and accepted requirements first. Reuse explicit feature choices; the MVP defaults fill missing choices and do not overwrite a saved enabled feature. A later user request can enable any subset or all features. An MVP label alone does not reset an existing policy.

For an unset policy, record the following defaults in the existing engineering profile. These are engineering scope settings, not a requirement to build an in-app settings screen or a new configuration framework.

| Feature | Default | Effect while off |
| --- | --- | --- |
| `dynamic_type` | `off` | App-owned text stays at the recorded design size, regardless of the system text-size setting. |
| `voiceover` | `off` | Defer custom spoken descriptions, grouping, focus/order work and VoiceOver-specific checks. |
| `contrast` | `off` | Defer accessibility-specific palette adaptation and contrast audits. |
| `reduce_motion` | `off` | Defer additional reduced-motion behavior and its checks. |
| `reduce_transparency` | `off` | Defer additional transparency alternatives and their checks. |
| `bold_text` | `off` | Defer additional Bold Text adaptation and its checks. |
| `differentiate_without_color` | `off` | Defer additional non-color cues and their checks. |
| `alternative_input` | `off` | Defer custom Voice Control, Switch Control and keyboard/focus adaptation and their checks. Split these into separate choices when requested. |

Use `on` or `off` per feature. Add another capability as an independent choice when needed. Record the typography baseline, where it is applied, any existing implementation being retained, and the applicable verification. UI-test identification is a separate requirement and remains available for both states.

Except for the explicit fixed-text contract of `dynamic_type: off`, off means feature-specific implementation and verification are deferred. Keep native control semantics and existing useful accessibility behavior. Do not implement off by hiding controls from accessibility, removing labels, suppressing system assistive technologies, or changing device-wide settings. Record retained behavior without claiming complete support for a deferred feature. Existing explicit requirements that conflict with a default take precedence.

## Generate project instructions

Put the effective feature states and a conditional pointer to the canonical policy in AGENTS. Preserve the project's documentation language and paths. The entry must make these decisions unambiguous:

- Before UI changes, read the saved feature policy and typography baseline.
- While Dynamic Type is off, preserve fixed text sizing. Other off features have no adaptation or audit work in the current scope.
- Enable a feature only on an explicit user request or an already accepted requirement. Keep unrelated feature states unchanged.
- Keep stable `accessibilityIdentifier` values for UI automation regardless of the VoiceOver state.

The project-local policy must be understandable without access to this skill. Keep the full feature table in one canonical project document; AGENTS carries the effective summary and navigation. Include deferred work and selected checks in the SDD acceptance criteria and testing policy so another agent cannot silently expand the MVP scope.

## Fixed text while Dynamic Type is off

Within the authorized UI scope, use the design's existing point sizes and font tokens. Record the normal baseline category, using `.large` if the project does not specify one. Centralize the sizing policy at the existing typography or app-root boundary so later enablement has a known change location.

For SwiftUI, a single-value override fixes the environment size for the covered subtree:

```swift
AppRootView()
    .dynamicTypeSize(.large)
```

Apply the policy to each app-owned scene or presentation root that does not inherit it. Inspect nested overrides, custom fonts, `@ScaledMetric` and UIKit bridges for paths that still read the user's category. A range such as `.dynamicTypeSize(...DynamicTypeSize.large)` only caps growth and still permits smaller sizes; it does not meet the fixed-size contract. An explicit font on one view also does not establish an app-wide policy.

For UIKit text, use fixed point-size fonts and disable automatic content-size adjustment on owned labels/text views. Cover system-managed text in owned navigation, controls and presentations through a deployment-compatible content-size trait override when needed; a SwiftUI override alone is not proof that a UIKit bridge is fixed. Preserve unrelated traits. External system UI is outside the app-owned typography contract.

Choose the smallest compatible implementation for the current stack. Keep design tokens and the policy location reusable rather than scattering permanent scaling restrictions through every view. A policy-only preparation records the implementation gap; it does not claim the app's text has already been fixed or expand a documentation-only scope into UI rewrites.

## Enable selected features later

When the user enables a feature, update its canonical state, AGENTS summary, affected implementation and acceptance checks in the same change. A documented `on` without the needed implementation and verification is incomplete. Preserve existing folder conventions and other feature states.

- **VoiceOver only:** add the requested labels, values, traits, grouping, actions and focus behavior, with focused checks. Keep the fixed-text policy while Dynamic Type remains off.
- **Dynamic Type only:** remove or conditionally bypass fixed-category overrides at all relevant roots and bridges. Use scalable typography from the existing tokens, then verify the agreed normal and accessibility sizes for wrapping, clipping and usable controls. Other adaptations remain off.
- **Other features:** implement and verify that capability without enabling unrelated ones. A request for all features selects every recorded capability and its applicable checks; it is not permission to invent unrelated product features.

Do not assume an app becoming accessible requires a new architecture, an accessibility dependency or a runtime feature-flag system.

## UI-test identification stays independent

Give app-owned elements used by UI tests stable, nonlocalized `accessibilityIdentifier` values, for example `profile.saveButton`. Identify repeated items using stable item identity. Query those identifiers rather than translated labels or changing content.

`accessibilityLabel` is human-facing spoken content; `accessibilityIdentifier` is automation metadata. Retain suitable native or existing labels. Do not put a technical identifier into a spoken label, turn VoiceOver on merely to locate an element, or hide the element from accessibility to implement an off policy. Identifier availability alone is not evidence of VoiceOver support.

## Bounded verification

Keep the repository's functional build/test gates and identifier-based UI smoke checks. Add accessibility-specific adaptation work, audits and broad device/text-size matrices only for enabled capabilities.

For `dynamic_type: off`, a bounded check establishes that the fixed-size implementation is real: inspect the shared policy and compare representative app-owned text at a smaller category, the recorded baseline and an accessibility category. The text size must remain at its design baseline. Cover distinct SwiftUI/UIKit or presentation boundaries only when present; this is a fixed-sizing regression check, not a large-text adaptation project. Reuse existing evidence until relevant typography or policy code changes.

Record off features as `deferred / not run`, not passed accessibility checks. If the fixed-size check cannot run, report that gap. For this skill's documentation-only edits, package validation and behavioral instruction scenarios are appropriate; they do not prove an app was built or tested.

Official API references when choosing a compatible implementation:

- [SwiftUI single-value Dynamic Type override](https://developer.apple.com/documentation/swiftui/view/dynamictypesize(_:)-1m2tf)
- [UIKit automatic font scaling](https://developer.apple.com/documentation/uikit/scaling-fonts-automatically)
- [Accessibility and UI automation identifiers](https://developer.apple.com/videos/play/wwdc2025/344/)
