"""Run a complete or partial Clear or Light export from a private working directory."""
from argparse import ArgumentParser
import json
from pathlib import Path

from .render import read_plan, scan, render
from .publish import join, verify, chapters, movie
from heart.journey.playback import CHAPTERS


def parser():
    cli = ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='action', required=True)

    def command(name, *paths, threads=False, receipt=False):
        cmd = commands.add_parser(name)
        for arg in paths:
            cmd.add_argument(arg, type=Path)
        if threads:
            cmd.add_argument('--threads', type=int, default=2)
        if receipt:
            cmd.add_argument('--receipt', type=Path)
        return cmd

    command('scan', 'master', 'plan')
    draw = command('render', 'master', 'plan', 'cache', threads=True)
    draw.add_argument('--renderer', required=True, help='Trusted local module:function')
    draw.add_argument('--mode', choices=('u8', 'f32', 'u16'), default='u8')
    draw.add_argument('--crf', type=int, choices=(9, 12), default=12,
                      help='HEVC quality for replacement groups. Journey used 12')
    choice = draw.add_mutually_exclusive_group()
    choice.add_argument('--window', nargs=2, type=int, metavar=('FIRST', 'STOP'),
                        help='Whole scheduled groups overlapping this frame interval')
    choice.add_argument('--starts', nargs='+', type=int, help='Selected starts from scan')
    command('join', 'master', 'plan', 'cache', 'mix', 'output', receipt=True)
    check = command('verify', 'master', 'mix', 'output', receipt=True)
    check.add_argument('--plan', type=Path, help='Require the receipt to match this edit plan')
    parts = command('chapters', 'master', 'mix', 'folder', threads=True)
    parts.add_argument('--keys', nargs='+', choices=list(CHAPTERS))
    parts.add_argument('--verify', action='store_true')
    parts.add_argument('--records', type=Path, help='One numeric check per chapter')
    playback = command('movie', 'master', 'mix', 'srt', 'output', threads=True, receipt=True)
    playback.add_argument('--compact', action='store_true')
    return cli


def main():
    args = vars(parser().parse_args())
    fn = {'scan': scan, 'render': render, 'join': join, 'verify': verify,
          'chapters': chapters, 'movie': movie}[args.pop('action')]
    if args.get('plan') is not None:
        args['plan'] = read_plan(json.loads(args['plan'].read_text()))
    fn(**args)


if __name__ == '__main__':
    main()
