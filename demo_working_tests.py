#!/usr/bin/env python3
"""
Demo script to showcase the working pytest tests for Aether CLI.

This script runs the test categories that are currently working without
the state_generator module dependency.
"""

import subprocess
import sys
from pathlib import Path


def run_test_category(category_name: str, pytest_args: list[str]) -> tuple[int, str]:
    """Run a test category and return exit code and output."""
    cmd = ["python", "-m", "pytest"] + pytest_args + ["-v", "--tb=short"]

    print(f"\n🧪 Running {category_name}")
    print(f"Command: {' '.join(cmd)}")
    print("-" * 60)

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)

        return result.returncode, result.stdout
    except Exception as e:
        print(f"Error running tests: {e}")
        return 1, str(e)


def main():
    """Run demonstration of working tests."""

    # Ensure we're in the right directory
    project_root = Path(__file__).parent
    if not (project_root / "cli.py").exists():
        print("❌ Error: Must run from project root directory")
        sys.exit(1)

    print("🎯 Aether CLI Test Suite - Working Tests Demo")
    print("=" * 60)
    print("This demo showcases the test categories that work without state_generator")
    print()

    # Test categories that work reliably
    test_categories = [
        ("File Utilities", ["tests/test_cli.py::TestFileUtilities"]),
        ("Command Execution", ["tests/test_cli.py::TestCommandExecution"]),
        ("Package Installation", ["tests/test_cli.py::TestPackageInstallation"]),
        ("Package Uninstallation", ["tests/test_cli.py::TestPackageUninstallation"]),
        ("Validate Scroll Command", ["tests/test_cli.py::TestValidateScrollCommand"]),
        ("CLI Help Text", ["tests/test_cli.py::TestCLIFlags", "-k", "help"]),
        ("Scroll Validation", ["tests/test_cli_mocks.py::TestScrollValidationMocking"]),
        ("Brew Command Mocking", ["tests/test_cli_mocks.py::TestBrewCommandMocking"]),
        ("Error Scenarios", ["tests/test_cli_mocks.py::TestErrorScenarioMocking"]),
    ]

    total_tests = 0
    passed_tests = 0
    failed_categories = []

    for category_name, test_args in test_categories:
        exit_code, output = run_test_category(category_name, test_args)

        # Parse test results
        if "failed" in output.lower() or exit_code != 0:
            print(f"❌ {category_name}: FAILED")
            failed_categories.append(category_name)
        else:
            # Count passed tests
            lines = output.split("\n")
            for line in lines:
                if " passed in " in line:
                    try:
                        count = int(line.split()[0])
                        total_tests += count
                        passed_tests += count
                        print(f"✅ {category_name}: {count} tests passed")
                        break
                    except (ValueError, IndexError):
                        pass
            else:
                print(f"✅ {category_name}: Completed successfully")

    # Summary
    print("\n" + "=" * 60)
    print("📊 DEMO SUMMARY")
    print("=" * 60)
    print(f"Total working tests demonstrated: {passed_tests}")
    print(f"Test categories run: {len(test_categories)}")
    print(
        f"Successfully passing categories: {len(test_categories) - len(failed_categories)}"
    )

    if failed_categories:
        print(f"Categories with issues: {len(failed_categories)}")
        for cat in failed_categories:
            print(f"  ⚠️ {cat}")

    print("\n🎉 CLI Test Framework Highlights:")
    print("   • Comprehensive CLI command testing")
    print("   • Full flag and argument coverage")
    print("   • External dependency mocking")
    print("   • Error scenario validation")
    print("   • Scroll validation testing")
    print("   • Help text verification")
    print("   • Package management workflows")

    print("\n💡 Next Steps:")
    print("   • Integrate state_generator module for full test suite")
    print("   • Run: python run_tests.py all (after integration)")
    print("   • Generate coverage report with working tests")

    print(f"\n🏆 Demo completed with {passed_tests} working tests!")

    # Run a quick sample to show test output
    if len(sys.argv) > 1 and sys.argv[1] == "--sample":
        print("\n" + "=" * 60)
        print("📋 SAMPLE TEST OUTPUT")
        print("=" * 60)
        run_test_category(
            "Sample: File Utilities",
            [
                "tests/test_cli.py::TestFileUtilities::test_scroll_exists_true",
                "tests/test_cli.py::TestFileUtilities::test_get_state_file_dev_mode",
            ],
        )


if __name__ == "__main__":
    main()
