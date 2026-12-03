import json
import sys

def main():
    with open("build/benchmark-github.json", "r", encoding="utf-8-sig") as f:
        cpp_raw = json.load(f)
    cpp_data = {item["name"]: item["value"] for item in cpp_raw}

    with open("build/benchmark-javascript.json", "r", encoding="utf-8-sig") as f:
        js_raw = json.load(f)
    js_data = {item["name"]: item["value"] for item in js_raw}

    print(f"{'Schema / Benchmark Suite':<36} | {'C++ Blaze (ns)':<15} | {'JS Blaze (ns)':<15} | {'Speedup (C++ vs JS)':<20}")
    print("-" * 92)

    total_cpp = 0.0
    total_js = 0.0
    count = 0

    for js_name in sorted(js_data.keys()):
        js_val = js_data[js_name]
        cpp_name = js_name.replace("-", "_")
        cpp_val = cpp_data.get(cpp_name, cpp_data.get(js_name))

        short_name = js_name.replace("E2E_Evaluator_", "")
        if cpp_val:
            speedup = js_val / cpp_val
            total_cpp += cpp_val
            total_js += js_val
            count += 1
            print(f"{short_name:<36} | {cpp_val:15,.0f} | {js_val:15,.0f} | {speedup:19.2f}x faster")
        else:
            print(f"{short_name:<36} | {'N/A':<15} | {js_val:15,.0f} | {'N/A':<20}")

    if count > 0:
        print("-" * 92)
        overall_speedup = total_js / total_cpp
        print(f"{'AVERAGE / OVERALL':<36} | {total_cpp/count:15,.0f} | {total_js/count:15,.0f} | {overall_speedup:19.2f}x faster")

    print("\nBenchmark Category Breakdown:")
    compilers = [b for b in cpp_raw if b["name"].startswith("E2E_Compiler_")]
    evaluators = [b for b in cpp_raw if b["name"].startswith("E2E_Evaluator_")]
    micros = [b for b in cpp_raw if b["name"].startswith("Micro_")]
    jsonld = [b for b in cpp_raw if b["name"].startswith("JSONLD_")]
    alterschema = [b for b in cpp_raw if b["name"].startswith("Alterschema_")]
    testsuite = [b for b in cpp_raw if b["name"].startswith("TestSuite_")]
    print(f"Total C++ Benchmarks Executed: {len(cpp_raw)}")
    print(f"  - E2E Compilers: {len(compilers)}")
    print(f"  - E2E Evaluators: {len(evaluators)}")
    print(f"  - Microbenchmarks: {len(micros)}")
    print(f"  - JSON-LD Benchmarks: {len(jsonld)}")
    print(f"  - Alterschema Benchmarks: {len(alterschema)}")
    print(f"  - TestSuite Benchmarks: {len(testsuite)}")
    print(f"Total JavaScript Benchmarks Executed: {len(js_raw)}")

if __name__ == "__main__":
    main()

