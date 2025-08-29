#!/usr/bin/env python3
"""
Test runner script for Aether CLI.

This script provides a convenient way to run tests with different configurations
and options without having to remember pytest command line arguments.
"""

import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], description: str = "") -> int:
    """Run a command and return the exit code."""
    if description:
        print(f"\n🔄 {description}")

    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)

    if result.returncode == 0:
        print("✅ Success")
    else:
        print("❌ Failed")

    return result.returncode


def main():
    """Main test runner function."""

    # Ensure we're in the right directory
    project_root = Path(__file__).parent
    if not (project_root / "cli.py").exists():
        print("❌ Error: Must run from project root directory")
        sys.exit(1)

    # Parse command line arguments
    args = sys.argv[1:]

    if not args or args[0] in ["-h", "--help"]:
        print_help()
        sys.exit(0)

    command = args[0]
    extra_args = args[1:]

    # Base pytest command
    base_cmd = ["python", "-m", "pytest"]

    if command == "all":
        # Run all tests
        cmd = base_cmd + ["tests/", "-v"] + extra_args
        exit_code = run_command(cmd, "Running all tests")

    elif command == "unit":
        # Run unit tests only
        cmd = base_cmd + ["tests/", "-m", "unit", "-v"] + extra_args
        exit_code = run_command(cmd, "Running unit tests")

    elif command == "integration":
        # Run integration tests only
        cmd = base_cmd + ["tests/", "-m", "integration", "-v"] + extra_args
        exit_code = run_command(cmd, "Running integration tests")

    elif command == "cli":
        # Run CLI tests only
        cmd = base_cmd + ["tests/", "-m", "cli", "-v"] + extra_args
        exit_code = run_command(cmd, "Running CLI tests")

    elif command == "coverage":
        # Run tests with coverage
        cmd = (
            base_cmd
            + [
                "tests/",
                "--cov=cli",
                "--cov=schemas",
                "--cov=state_generator",
                "--cov-report=term-missing",
                "--cov-report=html:htmlcov",
                "-v",
            ]
            + extra_args
        )
        exit_code = run_command(cmd, "Running tests with coverage")

        if exit_code == 0:
            print("\n📊 Coverage report generated in htmlcov/index.html")

    elif command == "fast":
        # Run tests without slow ones
        cmd = base_cmd + ["tests/", "-m", "not slow", "-v"] + extra_args
        exit_code = run_command(cmd, "Running fast tests")

    elif command == "parallel":
        # Run tests in parallel (requires pytest-xdist)
        cmd = base_cmd + ["tests/", "-n", "auto", "-v"] + extra_args
        exit_code = run_command(cmd, "Running tests in parallel")

    elif command == "file":
        # Run specific test file
        if not extra_args:
            print("❌ Error: Must specify test file")
            sys.exit(1)

        test_file = extra_args[0]
        if not test_file.startswith("tests/"):
            test_file = f"tests/{test_file}"
        if not test_file.endswith(".py"):
            test_file = f"{test_file}.py"

        cmd = base_cmd + [test_file, "-v"] + extra_args[1:]
        exit_code = run_command(cmd, f"Running tests in {test_file}")

    elif command == "function":
        # Run specific test function
        if len(extra_args) < 2:
            print("❌ Error: Must specify test file and function")
            print(
                "Example: python run_tests.py function test_cli TestInitCommand::test_init_success"
            )
            sys.exit(1)

        test_file = extra_args[0]
        test_function = extra_args[1]

        if not test_file.startswith("tests/"):
            test_file = f"tests/{test_file}"
        if not test_file.endswith(".py"):
            test_file = f"{test_file}.py"

        test_path = f"{test_file}::{test_function}"
        cmd = base_cmd + [test_path, "-v"] + extra_args[2:]
        exit_code = run_command(cmd, f"Running {test_function}")

    elif command == "watch":
        # Watch mode (requires pytest-watch)
        try:
            cmd = ["ptw", "tests/", "--"] + ["-v"] + extra_args
            exit_code = run_command(cmd, "Starting watch mode")
        except FileNotFoundError:
            print("❌ Error: pytest-watch not installed")
            print("Install with: pip install pytest-watch")
            sys.exit(1)

    elif command == "debug":
        # Debug mode with verbose output
        cmd = (
            base_cmd
            + ["tests/", "-vvv", "--tb=long", "--capture=no", "--disable-warnings"]
            + extra_args
        )
        exit_code = run_command(cmd, "Running tests in debug mode")

    elif command == "lint":
        # Run linting and formatting checks
        exit_codes = []

        # Check if tools are available
        tools = {
            "black": "code formatting",
            "isort": "import sorting",
            "flake8": "linting",
            "mypy": "type checking",
        }

        for tool, description in tools.items():
            try:
                if tool == "black":
                    cmd = ["black", "--check", "--diff", "."]
                elif tool == "isort":
                    cmd = ["isort", "--check-only", "--diff", "."]
                elif tool == "flake8":
                    cmd = ["flake8", "cli.py", "tests/", "schemas/"]
                elif tool == "mypy":
                    cmd = ["mypy", "cli.py", "schemas/"]

                exit_code = run_command(cmd, f"Running {tool} - {description}")
                exit_codes.append(exit_code)

            except FileNotFoundError:
                print(f"⚠️  {tool} not installed, skipping")

        exit_code = max(exit_codes) if exit_codes else 0

    elif command == "install-deps":
        # Install test dependencies
        dependencies = [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "pytest-mock>=3.10.0",
            "pytest-typer>=0.0.14",
            "pytest-xdist>=3.0.0",  # For parallel execution
        ]

        cmd = ["pip", "install"] + dependencies
        exit_code = run_command(cmd, "Installing test dependencies")

    else:
        print(f"❌ Error: Unknown command '{command}'")
        print_help()
        sys.exit(1)

    sys.exit(exit_code)


def print_help():
    """Print help message."""
    help_text = """
🧪 Aether Test Runner

Usage: python run_tests.py <command> [options]

Commands:
  all              Run all tests
  unit             Run unit tests only
  integration      Run integration tests only
  cli              Run CLI tests only
  coverage         Run tests with coverage report
  fast             Run tests excluding slow ones
  parallel         Run tests in parallel
  file <file>      Run tests in specific file
  function <file> <func>  Run specific test function
  debug            Run tests with verbose debugging
  watch            Run tests in watch mode (auto-rerun on changes)
  lint             Run code quality checks (black, isort, flake8, mypy)
  install-deps     Install test dependencies

Examples:
  python run_tests.py all
  python run_tests.py coverage
  python run_tests.py file test_cli
  python run_tests.py function test_cli TestInitCommand::test_init_success
  python run_tests.py unit -k "not slow"
  python run_tests.py all --tb=short

Options:
  Any additional arguments are passed directly to pytest.

Markers:
  unit             Unit tests
  integration      Integration tests
  cli              CLI-specific tests
  slow             Slow-running tests

For more pytest options, see: pytest --help
"""
    print(help_text)


if __name__ == "__main__":
    main()
