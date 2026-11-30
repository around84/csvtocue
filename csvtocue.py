import sys
from pathlib import Path
import configparser

# Determine base directory (works both for .py script and PyInstaller .exe)
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

config_path = BASE_DIR / 'config.cfg'

if not config_path.exists():
    print(f"Error: config.cfg not found in {BASE_DIR}\n")
    input("Press Enter to exit...")
    sys.exit(1)

# Read configuration
config = configparser.ConfigParser()
with config_path.open(encoding='utf-8') as cfg_file:
    config.read_file(cfg_file)

raw_input = Path(config.get('main', 'inputfile'))
raw_output = Path(config.get('main', 'outputfile'))

input_file = raw_input if raw_input.is_absolute() else BASE_DIR / raw_input
output_file = raw_output if raw_output.is_absolute() else BASE_DIR / raw_output

podcast_filename = config.get('main', 'podcastfilename')
podcast_performer = config.get('main', 'podcastperformer')
podcast_date = config.get('main', 'podcastdate')
podcast_title = config.get('main', 'podcasttitle')
podcast_genre = config.get('main', 'podcastgenre')


def convert_time(time_str):
    """Convert HH:MM:SS.ms or MM:SS.ms to CUE format MM:SS:FF (75 fps)."""
    if "." in time_str:
        main_time, ms_part = time_str.split(".", 1)
        ms_fraction = float("0." + ms_part)
        frames = min(round(ms_fraction * 75), 74)
    else:
        main_time = time_str
        frames = 0

    parts = main_time.split(":")
    if len(parts) > 2:
        minutes = int(parts[0]) * 60 + int(parts[1])
        seconds = int(parts[2])
    else:
        minutes = int(parts[0])
        seconds = int(parts[1])

    return f"{minutes:02d}:{seconds:02d}:{frames:02d}"


def escape_cue_text(text):
    """Replace double quotes so they don't break CUE string literals."""
    return text.replace('"', "'").strip()


if input_file.exists():
    print(f"Open file {input_file} to read")

    with input_file.open(mode='r', encoding='utf-8') as f:
        lines = [line.rstrip('\r\n') for line in f]

    # Remove header row and filter out empty lines
    data_lines = [line for line in lines[1:] if line.strip()]
    print(f"Found {len(data_lines)} lines\n")

    if len(data_lines) > 99:
        print(
            f"Warning: Found {len(data_lines)} chapters, but CUE format supports "
            f"a maximum of 99 tracks. Only the first 99 chapters will be exported.\n"
        )
        data_lines = data_lines[:99]

    with output_file.open(mode='w', encoding='utf-8') as out:
        comment = "Created by CSVtoCUE by Dmitriy Zombak (Zavtracast)"
        header = (
            f'REM GENRE {podcast_genre}\n'
            f'REM DATE {podcast_date}\n'
            f'REM COMMENT "{comment}"\n'
            f'PERFORMER "{escape_cue_text(podcast_performer)}"\n'
            f'TITLE "{escape_cue_text(podcast_title)}"\n'
            f'FILE "{podcast_filename}"'
        )
        out.write(header)

        for track_index, line in enumerate(data_lines, start=1):
            columns = line.split("\t")
            chapter_name = escape_cue_text(columns[0])
            cue_time = convert_time(columns[1].strip())
            track_num = f"{track_index:02d}"

            track_block = (
                f'\n    TRACK {track_num} AUDIO'
                f'\n        TITLE "{chapter_name}"'
                f'\n        PERFORMER "{escape_cue_text(podcast_performer)}"'
                f'\n        INDEX 01 {cue_time}'
            )
            out.write(track_block)

    print(f"Everything done. Results are in output file {output_file}\n")
else:
    print(f"File {input_file} not found! Please double check the export settings!\n")

input("Press Enter to exit...")
