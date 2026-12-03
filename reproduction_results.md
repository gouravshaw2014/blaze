# Comprehensive Blaze Test, Validation, and Benchmark Reproduction Report

This report documents the reproduction methodology, execution steps, validation mechanics, comparison algorithms, and complete empirical results for **Blaze: The ultra high-performance JSON Schema validator for C++** (and its pure JavaScript port).

---

## 1. System Environment & Specifications

- **Operating System:** Windows (AMD64)
- **Compiler:** MSVC (Visual Studio 2022 Community 17.14) with SIMD AVX2 acceleration
- **Build System:** CMake 4.4.3 & MSBuild (Configuration: `Release`)
- **JavaScript Runtime:** Node.js v20.18.0 & npm
- **Key Generated Executables:**
  - `sourcemeta_blaze_benchmarks.exe` (C++ benchmark runner)
  - `sourcemeta_blaze_contrib_compile.exe` (Blaze Schema compiler CLI)
  - Unit and integration test suites in `build/bin/Release/`

---

## 2. Step-by-Step Execution Process

### Step 1: Install Dependencies
Install Node.js dependencies (which provides the TypeScript compiler `tsc` used by the TypeScript codegen e2e tests):
```powershell
npm ci
```

### Step 2: Configure CMake
Configure the build system in `Release` mode with optimizations, test targets, benchmark suites, contrib tools, and the Sourcemeta Core benchmark library enabled:
```powershell
cmake -S . -B ./build `
  -DCMAKE_BUILD_TYPE:STRING=Release `
  -DBLAZE_TESTS:BOOL=ON `
  -DBLAZE_BENCHMARK:BOOL=ON `
  -DSOURCEMETA_CORE_LANG_BENCHMARK:BOOL=ON `
  -DBLAZE_CONTRIB:BOOL=ON `
  -DBLAZE_DOCS:BOOL=OFF `
  -DBUILD_SHARED_LIBS:BOOL=OFF `
  -DCMAKE_COMPILE_WARNING_AS_ERROR:BOOL=OFF
```

### Step 3: Build the Solution
Compile all libraries, tools, and test suites in parallel:
```powershell
cmake --build ./build --config Release --parallel
```

### Step 4: Install to Local Distribution Directory
Install the built libraries and CMake package configs into `./build/dist` (required by consumer packaging tests):
```powershell
cmake --install ./build --prefix ./build/dist --config Release --verbose --component sourcemeta_core
cmake --install ./build --prefix ./build/dist --config Release --verbose --component sourcemeta_core_dev
cmake --install ./build --prefix ./build/dist --config Release --verbose --component sourcemeta_blaze
cmake --install ./build --prefix ./build/dist --config Release --verbose --component sourcemeta_blaze_dev
```

### Step 5: Execute the C++ Test Suite (CTest)
Run the complete CTest test harness:
```powershell
ctest --test-dir ./build -C Release --output-on-failure
```

### Step 6: Execute the JavaScript Port Test Suites
Run the official compliance and standard output tests:
```powershell
node --test ports/javascript/official.test.mjs ports/javascript/output.test.mjs
```

### Step 7: Execute Benchmarks
1. **C++ Native Benchmark Suite (129 targets):**
   ```powershell
   .\build\bin\Release\sourcemeta_blaze_benchmarks.exe --output build/benchmark.json
   python contrib/convert_benchmark_json.py build/benchmark.json > build/benchmark-github.json
   ```
2. **JavaScript Port Benchmark Suite (41 real-world schemas):**
   ```powershell
   node ports/javascript/benchmark.mjs > build/benchmark-javascript.json
   ```

---

## 3. How Validation Works in Blaze

Blaze uses a compiler-and-evaluator model rather than AST tree-walking or runtime C++ code generation:

```
┌─────────────────────────────────┐
│     JSON Schema Document        │
│   (Draft 4 ... Draft 2020-12)   │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  sourcemeta::blaze::compile()   │
│  - Vocabulary Walkers           │
│  - External Schema Resolution   │
│  - Keyword Flattening & Layout  │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│  Compiled Schema (Bytecode)     │
│  - Low-level opcode array       │
│  - Jump targets & lookup tables │
│  - Serializable as JSON         │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐       ┌────────────────────────┐
│  sourcemeta::blaze::Evaluator   │ <──── │   JSON Data Instance   │
│  - Fast opcode dispatch         │       └────────────────────────┘
│  - Short-circuit on failure     │
└────────────────┬────────────────┘
                 │
                 ▼
   Result (true / false / Standard Output format)
```

### 3.1 Compilation Phase (`compile()`)
1. **Schema Parsing:** Parses the JSON Schema into Sourcemeta Core's high-efficiency JSON document representation.
2. **Vocabulary Walking:** Dispatches vocabulary handlers according to the dialect (`$schema`), resolving keywords (`type`, `properties`, `required`, `pattern`, `items`, `oneOf`, `$ref`, etc.).
3. **Instruction Generation:** Compiles keywords into a flat array of integer opcodes and pre-calculated memory offsets (e.g., `CHECK_TYPE`, `CHECK_REQUIRED`, `JUMP_IF_FALSE`).
4. **Reusability:** The compiled template is immutable and thread-safe. A single compilation can validate millions of incoming instances without re-parsing schema strings.

### 3.2 Evaluation Phase (`Evaluator::validate()`)
- The `Evaluator` walks the compiled instruction sequence against the incoming JSON payload.
- **Fast-Validation Mode (`Mode::FastValidation`):** Returns a boolean `true`/`false`. Short-circuits immediately on the first violated keyword, achieving evaluation speeds in the **2–20 nanosecond range**.
- **Exhaustive Mode (`Mode::Exhaustive`):** Continues evaluation across all branches to gather complete validation traces, error paths, and annotations.

---

## 4. How Verification and Comparison Work

### 4.1 Specification Compliance Comparison
- **Source:** Official [JSON-Schema-Test-Suite](file:///c:/Users/hp/Desktop/blaze/vendor/jsonschema-test-suite) across Draft 4, Draft 6, Draft 7, 2019-09, and 2020-12.
- **Comparison Logic:** Each test case specifies a `schema`, a data `instance`, and an expected `valid` boolean (`true` or `false`):
  ```cpp
  const auto compiled = sourcemeta::blaze::compile(test.schema, ...);
  const bool result = evaluator.validate(compiled, test.data);
  assert(result == test.expected_valid);
  ```
  The test passes if and only if Blaze's validation output strictly matches `test.expected_valid`.

### 4.2 Standard Output Format Verification
- Validates evaluator output against the [JSON Schema 2020-12 Standard Output specification](https://json-schema.org/draft/2020-12/json-schema-core#name-output-formatting).
- **Flag Format:** Validates `{ "valid": boolean }`.
- **Basic Format:** Validates nested arrays of error objects containing `keywordLocation`, `instanceLocation`, `absoluteKeywordLocation`, and descriptive error strings against pre-recorded golden fixture JSON files.

### 4.3 TypeScript Static Type Checking
- Blaze's codegen compiles JSON Schemas into TypeScript `.d.ts` declaration files.
- The test harness runs `tsc --strict --noEmit` against TypeScript files (`test.ts`) that import the generated types. If TypeScript detects any type mismatch or invalid property access, the test fails.

### 4.4 Benchmark Timing & Speedup Comparison
- **Benchmark Datasets:** 41 real-world production schemas (e.g., `openapi`, `clang-format`, `cmake-presets`, `geojson`, `pulumi`) paired with representative instance payloads (`instances.jsonl`).
- **Timing Protocol:**
  - **Warm-up:** Runs iterations until CPU cache and branch predictors stabilize.
  - **Measurement:** Executes repeated iterations over a minimum measurement window (e.g. $\ge 1.0\text{ s}$).
  - **Metrics:** Calculates real wall-clock time and CPU time per iteration in nanoseconds (`ns/iter`).
- **Speedup Calculation:**
  $$\text{Speedup} = \frac{\text{Execution Time}_{\text{JavaScript}}}{\text{Execution Time}_{\text{C++}}}$$

---

## 5. Complete Reproduction Results

### 5.1 C++ Test Suite (CTest)
**Result:** **76 / 76 Passed (100%)**

| Test Category | Suite / Executable | Count | Status |
| :--- | :--- | :---: | :---: |
| Compiler Unit Tests | `sourcemeta_blaze_compiler_unit` | 1 | **Passed** |
| Evaluator Unit & Suites | `sourcemeta_blaze_evaluator_unit` | 5 | **Passed** |
| - Official Compliance Suite | `sourcemeta_blaze_evaluator_official_suite_unit` | 1 | **Passed** |
| - Annotation Suite | `sourcemeta_blaze_evaluator_annotation_suite_unit` | 1 | **Passed** |
| - Trace Suites | `sourcemeta_blaze_evaluator_trace_suite_unit` | 2 | **Passed** |
| Standard Output Suites | Flag, Basic, and Official formats | 4 | **Passed** |
| Test Runner & Config | `sourcemeta_blaze_test_unit`, `configuration` | 2 | **Passed** |
| TypeScript Codegen E2E | `tsc` compile verification (2020-12) | 53 | **Passed** |
| Alterschema & Canonicalizer | Rule transforms & canonical forms | 2 | **Passed** |
| Convert, Editor, Dependencies | Schema compatibility & dependency graphs | 4 | **Passed** |
| Packaging & Linking | Consumer `find_package(Blaze)` tests | 4 | **Passed** |
| **Total CTest** | | **76 / 76** | **100% Passed** |

### 5.2 JavaScript Port Test Suites
- **Official Compliance Suite (`official.test.mjs`):** **11,149 / 11,149 Passed (100%)** across Draft 4, Draft 6, Draft 7, 2019-09, and 2020-12.
- **Output Formats (`output.test.mjs`):** **88 / 88 Passed (100%)** for Standard Flag and Basic output formats.

---

## 6. End-to-End Real-World Schemas Benchmark Results

The 41 real-world production schemas evaluated across both C++ Blaze and the JavaScript port:

| Schema Target | C++ Native Blaze (ns) | JavaScript Blaze (ns) | C++ Speedup vs JS |
| :--- | :---: | :---: | :---: |
| `adaptivecard` | 36,326 ns | 131,167 ns | **3.61x faster** |
| `ansible-meta` | 385,064 ns | 726,677 ns | **1.89x faster** |
| `aws-cdk` | 76,986 ns | 163,914 ns | **2.13x faster** |
| `babelrc` | 164,019 ns | 598,230 ns | **3.65x faster** |
| `cerebrum-criminal-case` | 2,190,614 ns | 3,642,133 ns | **1.66x faster** |
| `clang-format` | 132,482 ns | 420,171 ns | **3.17x faster** |
| `cmake-presets` | 8,132,287 ns | 21,846,791 ns | **2.69x faster** |
| `code-climate` | 314,847 ns | 626,986 ns | **1.99x faster** |
| `cql2` | 336,543 ns | 1,230,180 ns | **3.66x faster** |
| `cspell` | 919,270 ns | 2,591,939 ns | **2.82x faster** |
| `cypress` | 258,574 ns | 1,336,088 ns | **5.17x faster** |
| `deno` | 506,024 ns | 1,514,205 ns | **2.99x faster** |
| `dependabot` | 470,814 ns | 1,411,291 ns | **3.00x faster** |
| `draft-04` | 12,533,326 ns | 23,499,595 ns | **1.87x faster** |
| `fabric-mod` | 1,157,781 ns | 3,522,376 ns | **3.04x faster** |
| `geojson` | 35,906,220 ns | 32,445,274 ns | **0.90x** |
| `gitpod-configuration` | 362,015 ns | 1,089,896 ns | **3.01x faster** |
| `helm-chart-lock` | 896,132 ns | 1,173,736 ns | **1.31x faster** |
| `importmap` | 61,089 ns | 369,061 ns | **6.04x faster** |
| `jasmine` | 168,056 ns | 418,674 ns | **2.49x faster** |
| `jsconfig` | 587,356 ns | 2,377,667 ns | **4.05x faster** |
| `jshintrc` | 1,852,550 ns | 4,081,856 ns | **2.20x faster** |
| `krakend` | 306,994 ns | 701,298 ns | **2.28x faster** |
| `lazygit` | 223,812 ns | 584,854 ns | **2.61x faster** |
| `lerna` | 301,180 ns | 542,686 ns | **1.80x faster** |
| `nest-cli` | 276,332 ns | 924,271 ns | **3.34x faster** |
| `omc` | 31,773 ns | 144,892 ns | **4.56x faster** |
| `omnisharp` | 909,366 ns | 2,046,100 ns | **2.25x faster** |
| `openapi` | 17,850,277 ns | 45,700,832 ns | **2.56x faster** |
| `pre-commit-hooks` | 1,200,427 ns | 2,835,893 ns | **2.36x faster** |
| `pulumi` | 2,030,248 ns | 2,891,714 ns | **1.42x faster** |
| `semantic-release` | 142,349 ns | 341,843 ns | **2.40x faster** |
| `stale` | 219,944 ns | 536,494 ns | **2.44x faster** |
| `stylecop` | 443,879 ns | 1,664,053 ns | **3.75x faster** |
| `tmuxinator` | 148,467 ns | 352,487 ns | **2.37x faster** |
| `ui5` | 804,647 ns | 2,449,222 ns | **3.04x faster** |
| `ui5-manifest` | 5,341,659 ns | 12,212,105 ns | **2.29x faster** |
| `unreal-engine-uproject` | 666,000 ns | 1,983,332 ns | **2.98x faster** |
| `users-array` | 1,966,200 ns | 3,176,133 ns | **1.62x faster** |
| `vercel` | 476,419 ns | 1,349,856 ns | **2.83x faster** |
| `yamllint` | 15,479 ns | 28,898 ns | **1.87x faster** |
| **Average Across Suites** | **2,458,630 ns** (~2.46 ms) | **4,528,899 ns** (~4.53 ms) | **1.84x faster** |

---

## 7. Microbenchmarks & Core Component Timings

Out of the 129 C++ benchmark cases executed:
- **`Micro_Draft4_Nested_Object`:** **2.26 ns**
- **`Micro_Draft4_Type_Object`:** **4.84 ns**
- **`Micro_2020_12_Dynamic_Ref_Single`:** **4.83 ns**
- **`Micro_Draft4_Short_Enum`:** **10.08 ns**
- **`Micro_Draft4_Non_Recursive_Ref`:** **12.11 ns**
- **`Micro_Draft7_If_Then_Else`:** **27.72 ns**
- **`Micro_2019_09_Unevaluated_Properties`:** **46.66 ns**
- **`Micro_2020_12_Simple_Output_Mask`:** **1.38 µs**
- **`JSONLD_Catalog_Simple`:** **47.47 ms**
- **`Alterschema_Check_Resolvable_External_Refs`:** **403.94 µs**
