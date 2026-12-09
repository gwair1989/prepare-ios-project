# A local Swift package for pure logic

A simulator run pays a fixed price before its first test starts: about 90 s on an M1 Mac with 16 GB (35–42 s to boot a new simulator, about 50 s to launch the test run). A package run costs seconds, needs no simulator and no machine slot. So logic that needs no model, client or view lives in a local package and is tested with `swift test` on the Mac.

Create the package only after the owner said yes: it edits the project file.

## What belongs in it

- Domain values, the rules computed from them, parsing, formatting, signal or numeric math, and their fixtures.
- Imports that exist on macOS and need no app host: Foundation, Accelerate, CryptoKit, Synchronization, and the value types of CoreMedia and CoreVideo.
- Outside the package: views, `@Observable` models, clients of system services, anything that imports SwiftUI, UIKit or a capture, store or health framework.

Types the app uses are `public`. Nothing in the package is isolated to the main actor by default.

## Create it

Name it after the app, for example `ExampleCore`, at the repository root.

```swift
// swift-tools-version: 6.2
import PackageDescription

let package = Package(
  name: "ExampleCore",
  platforms: [.iOS(.v18), .macOS(.v15)],
  products: [.library(name: "ExampleCore", targets: ["ExampleCore"])],
  targets: [
    .target(name: "ExampleCore"),
    .testTarget(name: "ExampleCoreTests", dependencies: ["ExampleCore"]),
  ],
  swiftLanguageModes: [.v5]
)
```

- `platforms`: the deployment minimum of the app, and a macOS version no newer than the one on the build Mac. The tests run on macOS.
- `swiftLanguageModes`: the language version of the app target (`SWIFT_VERSION`). Raising it is a separate decision of the owner.
- The tools version: that of the toolchain the project builds with (`swift --version`), and no newer than the one on CI.
- The library target needs one Swift file to build. Start with `Sources/ExampleCore/ExampleCore.swift` that holds a documented empty namespace, `public enum ExampleCore {}`; the first real type replaces it.
- A declared test target needs its folder. Until the first test exists, keep `Tests/ExampleCoreTests/.gitkeep`; SwiftPM then warns and builds. Without the folder it fails.
- Do not write a test only to have one. A package with no test files is reported as untested, which is true.

## Link it to the app target

Find the project format first: `Example.xcodeproj/project.xcproj` is the JSON format of Xcode 27, `project.pbxproj` is the older one.

**JSON format (verified with Xcode 27.2).** Add at the top level:

```json
"packages": [
  { "kind": "local", "path": "ExampleCore" },
],
```

and in the app target:

```json
"package-product-members": [
  { "product-name": "ExampleCore", "build-phase": { "build-phase": "frameworks" } },
],
```

**`project.pbxproj`.** The link is made in Xcode, by the owner: File → Add Package Dependencies → Add Local, choose the `ExampleCore` folder, and add its library to the app target. The owner heard of this step with the decision on the package. Create the package first, ask for the step, then go on with the proof below. This format is not edited by hand here.

Link the package to the app target only. A test bundle hosted in the app reaches the package through the app; a second link can duplicate symbols.

## Tell the runner and the tools

- `config/agent-build.json`: add the folder to `packages` and to `source_directories`.
- Lint configuration: include the folder. The formatter takes it from `source_directories`.
- `.gitignore`: `.build/` and `.swiftpm/`. The runner builds outside the folder; these appear after a build by hand or in Xcode.

## Prove it

1. `scripts/test-core` prints `PACKAGE ExampleCore: no test files; nothing is claimed for it`, or the number of tests that passed. Its manifest has no simulator and no `lock_wait_seconds`.
2. The first `scripts/build` after the link passes, and its `build-for-testing.log` has lines with `(in target 'ExampleCore' from project 'ExampleCore')`. A later build that compiles nothing has none.

## Notes for the first tests

- A parameterized test is measured as one test: the wall time of all its arguments, which run in parallel. Split a test that comes near the budget.
- Fixtures are package resources: declare them in the test target (`resources: [.copy("Fixtures")]`) and read them through `Bundle.module`.
- Package tests run outside the machine slot, sometimes beside another run. A test that normally takes more than a third of its budget is already too slow.
