import sys
import click
from anitr.app import main_menu

@click.command()
@click.option('--disable-rpc', is_flag=True, help='Discord Rich Presence desteğini devre dışı bırakır.')
@click.version_option(version='1.0.0', prog_name='anitr-cli-python')
def cli(disable_rpc):
    """Terminalde Türkçe altyazılı anime arama ve izleme aracı (Python Port)"""
    # Initialize some things if needed
    main_menu()

if __name__ == '__main__':
    cli()
