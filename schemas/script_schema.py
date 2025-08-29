from typing import List, Optional

from pydantic import BaseModel


class Script(BaseModel):
    """
    Represents a script execution with command and optional arguments.
    Used for install, uninstall, and other script-based operations.
    """

    command: str
    args: Optional[List[str]] = None

    def to_command_list(self) -> List[str]:
        """
        Convert the script to a list suitable for subprocess execution.

        Returns:
            List of command parts: [command, arg1, arg2, ...]
        """
        result = [self.command]
        if self.args:
            result.extend(self.args)
        return result

    def to_shell_string(self) -> str:
        """
        Convert the script to a shell command string.

        Returns:
            Shell command string with properly quoted arguments
        """
        if not self.args:
            return self.command

        # Simple shell escaping - wrap args with spaces in quotes
        escaped_args = []
        for arg in self.args:
            if " " in arg or '"' in arg or "'" in arg:
                # Escape double quotes and wrap in double quotes
                escaped_arg = '"' + arg.replace('"', '\\"') + '"'
                escaped_args.append(escaped_arg)
            else:
                escaped_args.append(arg)

        return f"{self.command} {' '.join(escaped_args)}"


class InstallScript(Script):
    """Script for installing a package."""

    pass


class UninstallScript(Script):
    """Script for uninstalling a package."""

    pass
