from pathlib import Path


class ScenarioPicker:
    def __init__(self, directory):
        # Store the folder where the scenario files are located.
        self.directory = Path(directory)

    def list_files(self):
        # Collect the JSON files found in the scenario folder.
        files = []

        for path in self.directory.glob("*.json"):
            if path.is_file():
                files.append(path)

        # Return the files in alphabetical order.
        return sorted(files)

    def browse(self):
        # The native dialog lets the player select a JSON outside the project.
        try:
            import tkinter
            from tkinter import filedialog
            root = tkinter.Tk()
        except (ImportError, RuntimeError) as error:
            raise ValueError('File dialog unavailable. Put the JSON in scenarios and reopen the menu.') from error
        except Exception as error:
            raise ValueError(f'Cannot open file dialog: {error}') from error
        try:
            root.withdraw()
            root.attributes('-topmost', True)
            name = filedialog.askopenfilename(parent=root, initialdir=str(self.directory),
                                              filetypes=[('JSON scenarios', '*.json')])
            return Path(name) if name else None
        finally:
            root.destroy()
