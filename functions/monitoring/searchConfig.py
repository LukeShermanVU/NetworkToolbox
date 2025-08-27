import os
import re
from functions.monitoring.log.informationalLog import log

running_configs_path = "resources/backups/referenceRunningConfigs"

def _linkify_objs(text: str) -> str:
    """
    Turn tokens like obj-foo into clickable links. Preserve newlines as <br>.
    """
    # First escape HTML special chars minimally (avoid breaking angle brackets in future)
    # If you later need full HTML escaping, import html.escape.
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(
        r'\b(obj-[^\s<]+)\b',
        r'<a href="/where_used/\1" class="object-link">\1</a>',
        text,
        flags=re.IGNORECASE,
    )
    return text.replace("\n", "<br>")

def _snippet_around_match(content: str, start: int, end: int, context_lines: int = 2) -> str:
    """
    Build a small snippet around a multi-line regex match.
    Shows up to `context_lines` before/after the matched block.
    """
    # Map byte offsets to line numbers quickly
    lines = content.splitlines(True)  # keepends
    offsets = []
    total = 0
    for ln in lines:
        offsets.append(total)
        total += len(ln)

    # Find the line indices that cover [start:end)
    def line_index_for_offset(off: int) -> int:
        # binary search could be used, but linear is fine for typical config sizes
        idx = 0
        for i, base in enumerate(offsets):
            if base <= off:
                idx = i
            else:
                break
        return idx

    start_li = line_index_for_offset(start)
    end_li = line_index_for_offset(max(end - 1, 0))

    lo = max(0, start_li - context_lines)
    hi = min(len(lines) - 1, end_li + context_lines)

    snippet = "".join(lines[lo:hi + 1])
    matched = content[start:end]

    # Emphasize the matched region (rudimentary)
    # Escape/linkify later; for now use a placeholder tag to avoid nesting issues
    safe_snippet = snippet.replace(matched, f"<<<MATCH>>>{matched}<<<ENDMATCH>>>", 1)

    # Linkify and line-break
    safe_snippet = _linkify_objs(safe_snippet)

    # Highlight markers → simple <mark>
    safe_snippet = safe_snippet.replace("<<<MATCH>>>", "<mark>").replace("<<<ENDMATCH>>>", "</mark>")
    return safe_snippet

def search_net_obj(pattern):
    log(f"Regex search for {pattern}")
    try:
        file_list = os.listdir(running_configs_path)
    except Exception as e:
        return f"Error accessing configs directory: {e}"

    relevant_devices = ""
    found_any = False

    # Multiline-aware, case-insensitive
    try:
        regex = re.compile(pattern, re.IGNORECASE | re.DOTALL)
    except re.error as e:
        return f"Invalid regular expression: {str(e)}"

    for filename in file_list:
        file_path = os.path.join(running_configs_path, filename)

        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as fh:
                content = fh.read()
        except Exception as e:
            log(f"Error reading file {filename}: {e}")
            continue

        output_filename = (
            filename.replace(".txt", "", 1)
                    .replace("_running_config", "")
                    .replace("-running-config", "")
        )

        # Find ALL matches across the whole file (supports multiline)
        matches = list(regex.finditer(content))
        if not matches:
            continue

        # Build snippets for UI (limit to first N to keep page light)
        snippets_html = []
        MAX_SNIPPETS = 8
        for i, m in enumerate(matches[:MAX_SNIPPETS]):
            snippets_html.append(
                f"<div class='hoverable-line'>{_snippet_around_match(content, m.start(), m.end())}</div>"
            )
        more = ""
        if len(matches) > MAX_SNIPPETS:
            more = f"<div class='hoverable-line tiny muted'>(+{len(matches)-MAX_SNIPPETS} more matches)</div>"

        relevant_devices += (
            f"<strong>{output_filename}:</strong>\n"
            + "\n".join(snippets_html)
            + (f"{more}\n" if more else "")
            + "<br><br>\n"
        )
        found_any = True

    if not found_any:
        return "No matches found in any network device configuration."
    
    return relevant_devices
