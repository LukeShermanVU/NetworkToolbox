import os
import re
from functions.monitoring.log.informationalLog import log

running_configs_path = "resources/backups/referenceRunningConfigs"

def search_net_obj(pattern):
    log(f"Regex search for {pattern}")
    file_list = os.listdir(running_configs_path)

    relevant_devices = ""
    found_any = False

    try:
        # Compile regex pattern safely
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        return f"Invalid regular expression: {str(e)}"

    for filename in file_list:
        found_lines = ""
        file_path = os.path.join(running_configs_path, filename)

        try:
            with open(file_path, 'r') as file:
                output_filename = (
                    filename.replace(".txt", "", 1)
                            .replace("_running_config", "")
                            .replace("-running-config", "")
                )
                lines = file.readlines()

                for i, line in enumerate(lines):
                    line_lower = line.lower()

                    if regex.search(line):
                        clickable_line = re.sub(
                            r'\b(obj-[^\s]+)\b',
                            r'<a href="/where_used/\1" class="object-link">\1</a>',
                            line.strip(),
                            flags=re.IGNORECASE
                        )
                        before_context = ''.join(lines[max(0, i - 2):i]).strip()
                        context_html = before_context.replace("\n", "<br>")
                        found_lines += (
                            f"<div class='hoverable-line' title='{context_html}'>"
                            f"{clickable_line}</div>\n"
                        )

                if found_lines:
                    relevant_devices += (
                        f"<strong>{output_filename}:</strong>\n{found_lines}<br><br>\n"
                    )
                    found_any = True

        except Exception as e:
            log(f"Error reading file {filename}: {e}")

    if not found_any:
        return "No matches found in any network device configuration."
    
    return relevant_devices
