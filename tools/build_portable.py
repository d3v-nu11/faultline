"""Build a standalone Python zip application from an explicit module allowlist."""
import argparse
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipapp import create_archive

ROOT = Path(__file__).resolve().parents[1]
MODULES = (
    'adapters', 'advanced_diagnosis', 'cli', 'comparison', 'configuration',
    'configuration_report', 'dhcp', 'diagnosis', 'history', 'investigation',
    'linux_adapters', 'linux_configuration', 'linux_network', 'linux_performance',
    'linux_resolver', 'linux_route', 'main', 'network', 'performance',
    'privacy', 'report_commands', 'reporting', 'route_trace', 'subnet',
    'system_info', 'terminal_ui',
)


def build(destination):
    destination = Path(destination).resolve()
    if destination.suffix != '.pyz':
        raise ValueError('Output must have a .pyz extension.')
    if destination.exists():
        raise FileExistsError(f'Refusing to replace {destination}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        staging = Path(directory)
        copyfile(ROOT / 'LICENSE', staging / 'LICENSE')
        package = staging / 'faultline'
        package.mkdir()
        for module in (*MODULES, '__init__', '__main__'):
            copyfile(ROOT / 'faultline' / f'{module}.py', package / f'{module}.py')
        (staging / '__main__.py').write_text(
            'from faultline.main import main\nraise SystemExit(main())\n', encoding='utf-8'
        )
        with destination.open('xb') as output:
            create_archive(staging, output, compressed=True)
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', default='dist/faultline.pyz')
    args = parser.parse_args()
    print(build(args.output))
