"""Translate English text into Serbian with Varsamel.

  python translate.py "The meeting starts at 10 o'clock."
  python translate.py --script cyrillic "Could not open file %s."
  python translate.py --model small < chapter.txt      # paragraphs separated by empty lines
  python translate.py                                  # paste text, then an empty line

Prints Latin and Cyrillic by default. Models are read from ./models (see README.md).
"""
import argparse
import sys

from varsamel import MODELS, Translator


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('texts', nargs='*', help='English text; none to read it from the keyboard or a file')
    parser.add_argument('--model', choices=MODELS, default='varsamel',
                        help='varsamel (best, default), teacher (best single model) or small (fastest)')
    parser.add_argument('--script', choices=['both', 'latin', 'cyrillic'], default='both')
    parser.add_argument('--models', default='models', help='Folder with the downloaded models')
    parser.add_argument('--beams', type=int, default=4)
    parser.add_argument('--cpu', action='store_true', help='Use the processor even when a GPU is available')
    args = parser.parse_args()
    translator = Translator(args.models, args.model, 'cpu' if args.cpu else None)
    scripts = ['latin', 'cyrillic'] if args.script == 'both' else [args.script]

    def show(text):
        for script in scripts:
            label = f'{script:8} ' if len(scripts) > 1 else ''
            print(label + translator.translate(text, script, args.beams), flush=True)
        if len(scripts) > 1:
            print(flush=True)

    if args.texts:
        for text in args.texts:
            show(text)
        return
    if sys.stdin.isatty():
        print(f'Varsamel ({args.model}, {translator.device}). Paste English text and press Enter on an empty '
              'line to translate it; an empty line with nothing before it quits.', flush=True)
    lines = []
    for line in sys.stdin:
        if line.strip():
            lines.append(line)
        elif lines:
            show(' '.join(lines))
            lines = []
        elif sys.stdin.isatty():
            break
    if lines:
        show(' '.join(lines))


if __name__ == '__main__':
    main()
