# Optional Codemagic distribution example

Read this only when Codemagic is the selected CI provider. [The YAML asset](../assets/ci/codemagic.example.yaml) is an anonymized copy of a supplied distribution workflow. It preserves its commands and publishing flags; it is not a generic test pipeline or a ready-to-run configuration.

## Required substitutions

| Placeholder | Value to supply |
| --- | --- |
| `<APP_STORE_CONNECT_INTEGRATION_NAME>` | Existing Codemagic App Store Connect integration name |
| `<PROVISIONING_PROFILE_REFERENCE_NAME>` | Uploaded provisioning profile reference name |
| `<DISTRIBUTION_CERTIFICATE_REFERENCE_NAME>` | Uploaded distribution certificate reference name |
| `<APP_BUNDLE_ID>` | Application bundle identifier |
| `<PROJECT_NAME>` | Existing Xcode project name without `.xcodeproj` |
| `<SHARED_SCHEME_NAME>` | Shared scheme name |
| `<APP_STORE_APPLE_ID>` | Numeric application Apple ID from App Store Connect |
| `<XCODE_VERSION>` | Available CI Xcode version compatible with the project |
| `<PATH_TO_PREPARE_XCODE_PROJECT_SCRIPT>` | Repository-relative path without `.swift` to the project's preparation helper |

The template expects a positive integer `PROJECT_BUILD_NUMBER` from CI. Its project-specific Swift helper is not bundled: inspect the real helper and its effects before keeping that step. Do not generate a no-op helper to make the template appear complete. The template is for an `.xcodeproj`; workspace adaptation needs inspection of the actual project and tool help.

## Adapt only the selected scope

For an anonymization-only request, preserve the commands and document placeholders. For project preparation, reconcile the example with existing CI, signing, tool versions and repository entry points rather than overwriting a working workflow. Never put credentials in YAML.

The source includes global DerivedData deletion and global Xcode macro/plugin trust preferences. Do not copy these steps into local/shared-machine commands. Adapting the distribution workflow to the harness isolation contract requires owned paths and an explicit command-scoped trust policy; it is a separate change from placeholder replacement.

The example submits to TestFlight, not the App Store. Preparing or validating YAML does not authorize an upload or publishing run. Retain required build/test gates; successful IPA creation alone does not prove tests or architectural conventions passed.

## Validate before use

Parse YAML, check every shell block without executing it, ensure no placeholders remain in the destination, verify referenced project/helper paths and shared scheme, and confirm signing references in the selected environment. Check current provider/tool documentation when adapting version-dependent commands. Record configuration validation, actual cloud execution and publication as separate outcomes; do not report external checks that did not occur.
