"""
Rich-based output management for Aether CLI.

This module provides a clean, professional output interface using Rich components
for progress tracking, status messages, and summaries with minimal emoji usage.
"""

from contextlib import contextmanager
from enum import Enum
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.spinner import Spinner
from rich.table import Table
from rich.text import Text


class OutputLevel(Enum):
    """Output verbosity levels."""

    QUIET = 0
    NORMAL = 1
    VERBOSE = 2


class Status(Enum):
    """Status types for operations."""

    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    SKIPPED = "skipped"


class OutputManager:
    """Manages all CLI output using Rich components."""

    def __init__(self, verbose: bool = False, quiet: bool = False):
        self.console = Console()
        self._verbose = verbose
        self.quiet = quiet

        # Determine output level
        if quiet:
            self.level = OutputLevel.QUIET
        elif verbose:
            self.level = OutputLevel.VERBOSE
        else:
            self.level = OutputLevel.NORMAL

    def _should_show(self, min_level: OutputLevel) -> bool:
        """Check if message should be shown based on current output level."""
        return self.level.value >= min_level.value

    def status_style(self, status: Status) -> str:
        """Get Rich style for status type."""
        styles = {
            Status.SUCCESS: "green",
            Status.ERROR: "red",
            Status.WARNING: "yellow",
            Status.INFO: "blue",
            Status.SKIPPED: "dim",
        }
        return styles.get(status, "white")

    def status_symbol(self, status: Status) -> str:
        """Get symbol for status type."""
        symbols = {
            Status.SUCCESS: "✓",  # Soft checkmark
            Status.ERROR: "✗",
            Status.WARNING: "!",
            Status.INFO: "i",
            Status.SKIPPED: "-",
        }
        return symbols.get(status, "•")

    def print(
        self,
        message: str,
        status: Optional[Status] = None,
        min_level: OutputLevel = OutputLevel.NORMAL,
    ):
        """Print a status message."""
        if not self._should_show(min_level):
            return

        if status:
            symbol = self.status_symbol(status)
            style = self.status_style(status)
            text = Text(f"{symbol} {message}", style=style)
        else:
            text = Text(message)

        self.console.print(text)

    def success(self, message: str, min_level: OutputLevel = OutputLevel.NORMAL):
        """Print a success message."""
        self.print(message, Status.SUCCESS, min_level)

    def error(self, message: str, min_level: OutputLevel = OutputLevel.NORMAL):
        """Print an error message."""
        self.print(message, Status.ERROR, min_level)

    def warning(self, message: str, min_level: OutputLevel = OutputLevel.NORMAL):
        """Print a warning message."""
        self.print(message, Status.WARNING, min_level)

    def info(self, message: str, min_level: OutputLevel = OutputLevel.NORMAL):
        """Print an info message."""
        self.print(message, Status.INFO, min_level)

    def skipped(self, message: str, min_level: OutputLevel = OutputLevel.NORMAL):
        """Print a skipped message."""
        self.print(message, Status.SKIPPED, min_level)

    def verbose(self, message: str):
        """Print a verbose-only message."""
        self.print(message, min_level=OutputLevel.VERBOSE)

    def warning_inline(self, message: str):
        """Print an inline warning without status symbol."""
        if self._should_show(OutputLevel.NORMAL):
            text = Text(f"  warning: {message}", style="dim yellow")
            self.console.print(text)

    def command_start(self, command: str, description: str = ""):
        """Announce the start of a command."""
        if not self._should_show(OutputLevel.NORMAL):
            return

        title = f"Aether {command}"
        if description:
            title += f" - {description}"

        if self.level == OutputLevel.VERBOSE:
            panel = Panel(
                Text(title, style="bold blue"), border_style="blue", padding=(0, 1)
            )
            self.console.print(panel)
        else:
            self.console.print(Text(title, style="bold blue"))

    def command_complete(self, summary: Dict[str, Any]):
        """Show command completion summary as a single line."""
        if not self._should_show(OutputLevel.NORMAL):
            return

        # Build single-line summary
        parts = []

        if summary.get("installed", 0) > 0:
            parts.append(f"{summary['installed']} installed")
        if summary.get("uninstalled", 0) > 0:
            parts.append(f"{summary['uninstalled']} uninstalled")
        if summary.get("updated", 0) > 0:
            parts.append(f"{summary['updated']} updated")
        if summary.get("settings_applied", 0) > 0:
            parts.append(f"{summary['settings_applied']} system settings touched")
        if summary.get("skipped", 0) > 0:
            parts.append(f"{summary['skipped']} skipped")

        if parts:
            summary_text = ", ".join(parts)
            if summary.get("success", True):
                self.success(f"Completed: {summary_text}")
            else:
                self.error(f"Completed with errors: {summary_text}")
        else:
            # No operations performed
            if summary.get("success", True):
                self.info("No changes needed")
            else:
                self.error("Operation failed")

        # Show detailed table only in verbose mode
        if self.level == OutputLevel.VERBOSE and len(summary) > 2:
            print()  # Add spacing
            table = Table(
                title="Detailed Summary", show_header=True, header_style="bold magenta"
            )
            table.add_column("Metric", style="cyan")
            table.add_column("Count", justify="right")

            for key, value in summary.items():
                if key in ["success"]:
                    continue
                display_key = key.replace("_", " ").title()
                if isinstance(value, list):
                    table.add_row(display_key, f"{len(value)} items")
                else:
                    table.add_row(display_key, str(value))

            self.console.print(table)

    def step_spinner(self, description: str, delay: float = 0.1):
        """Show a spinner for a single step operation."""
        if not self._should_show(OutputLevel.NORMAL):
            return StepContext(None, description, self)

        spinner = Spinner("dots", text=description, style="blue")
        return StepContext(spinner, description, self)

    @contextmanager
    def progress_context(self, description: str, total: Optional[int] = None):
        """Context manager for step-by-step operations with spinners."""
        if not self._should_show(OutputLevel.NORMAL):
            yield DummyStepManager()
            return

        yield StepManager(self)

    def table(
        self,
        title: str,
        headers: List[str],
        rows: List[List[str]],
        min_level: OutputLevel = OutputLevel.NORMAL,
    ):
        """Display a formatted table."""
        if not self._should_show(min_level):
            return

        table = Table(title=title, show_header=True, header_style="bold magenta")

        for header in headers:
            table.add_column(header)

        for row in rows:
            table.add_row(*row)

        self.console.print(table)

    def panel(
        self,
        content: str,
        title: str = "",
        style: str = "blue",
        min_level: OutputLevel = OutputLevel.NORMAL,
    ):
        """Display content in a panel."""
        if not self._should_show(min_level):
            return

        panel = Panel(
            content, title=title if title else None, border_style=style, padding=(0, 1)
        )
        self.console.print(panel)

    def dry_run_warning(self):
        """Show dry run warning."""
        if not self._should_show(OutputLevel.NORMAL):
            return

        self.panel(
            "This is a dry run. No actual changes will be made.",
            title="Dry Run Mode",
            style="yellow",
        )


class OperationTracker:
    """Tracks operation statistics for summary reporting."""

    def __init__(self):
        self.stats = {
            "installed": 0,
            "uninstalled": 0,
            "skipped": 0,
            "failed": 0,
            "settings_applied": 0,
            "errors": [],
            "warnings": [],
        }

    def increment(self, metric: str, amount: int = 1):
        """Increment a metric counter."""
        if metric in self.stats:
            self.stats[metric] += amount

    def add_error(self, error: str):
        """Add an error message."""
        self.stats["errors"].append(error)
        self.increment("failed")

    def add_warning(self, warning: str):
        """Add a warning message."""
        self.stats["warnings"].append(warning)

    def has_errors(self) -> bool:
        """Check if any errors occurred."""
        return len(self.stats["errors"]) > 0 or self.stats["failed"] > 0

    def has_warnings(self) -> bool:
        """Check if any warnings occurred."""
        return len(self.stats["warnings"]) > 0

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics."""
        summary = dict(self.stats)
        summary["success"] = not self.has_errors()
        return summary

    def reset(self):
        """Reset all statistics."""
        self.__init__()


# Global instances
_output_manager: Optional[OutputManager] = None
_operation_tracker: Optional[OperationTracker] = None


def get_output_manager() -> OutputManager:
    """Get the global output manager instance."""
    global _output_manager
    if _output_manager is None:
        _output_manager = OutputManager()
    return _output_manager


def get_operation_tracker() -> OperationTracker:
    """Get the global operation tracker instance."""
    global _operation_tracker
    if _operation_tracker is None:
        _operation_tracker = OperationTracker()
    return _operation_tracker


def set_output_manager(verbose: bool = False, quiet: bool = False):
    """Initialize the global output manager with settings."""
    global _output_manager
    _output_manager = OutputManager(verbose=verbose, quiet=quiet)


def set_operation_tracker():
    """Initialize a fresh operation tracker."""
    global _operation_tracker
    _operation_tracker = OperationTracker()


class StepContext:
    """Context manager for individual step operations with spinner."""

    def __init__(self, spinner, description: str, output_manager):
        self.spinner = spinner
        self.description = description
        self.output = output_manager
        self.live = None

    def __enter__(self):
        if self.spinner:
            self.live = Live(
                self.spinner, console=self.output.console, refresh_per_second=10
            )
            self.live.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.live:
            self.live.stop()

        if exc_type is None:
            # Success - just show the soft checkmark without status
            text = Text(f"✓ {self.description}", style="green")
            self.output.console.print(text)
        else:
            # Error occurred
            text = Text(f"✗ {self.description}", style="red")
            self.output.console.print(text)


class StepManager:
    """Manages multiple step operations."""

    def __init__(self, output_manager):
        self.output = output_manager

    def step(self, description: str):
        """Create a step context with spinner."""
        return self.output.step_spinner(description)


class DummyStepManager:
    """Dummy step manager for quiet mode."""

    def step(self, description: str):
        return DummyStepContext()


class DummyStepContext:
    """Dummy step context that does nothing."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
