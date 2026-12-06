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