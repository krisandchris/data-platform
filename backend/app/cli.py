import click
import requests
from pathlib import Path


API_BASE = "http://localhost:8000/api/v1"


@click.group()
def cli():
    """CV Data Platform CLI"""
    pass


@cli.group()
def auth():
    """Authentication commands"""
    pass


@auth.command()
@click.option("--server", default="http://localhost:8000", help="API server URL")
@click.option("--username", required=True, help="Username")
@click.option("--password", prompt=True, hide_input=True, help="Password")
def login(server: str, username: str, password: str):
    """Login to the platform"""
    response = requests.post(
        f"{server}/api/v1/auth/login",
        data={"username": username, "password": password},
    )
    if response.status_code == 200:
        data = response.json()
        click.echo(f"Login successful! Token: {data['access_token'][:20]}...")
    else:
        click.echo(f"Login failed: {response.text}")


@cli.group()
def project():
    """Project commands"""
    pass


@project.command("list")
def list_projects():
    """List all projects"""
    click.echo("Listing projects...")


@project.command("create")
@click.option("--name", required=True, help="Project name")
@click.option("--path", required=True, help="Storage path")
def create_project(name: str, path: str):
    """Create a new project"""
    click.echo(f"Creating project: {name}")


@cli.group()
def asset():
    """Asset commands"""
    pass


@asset.command("list")
@click.option("--project", help="Project name")
def list_assets(project: str):
    """List assets"""
    click.echo("Listing assets...")


@asset.command("upload")
@click.argument("path", type=click.Path(exists=True))
@click.option("--project", required=True, help="Project name")
def upload_asset(path: str, project: str):
    """Upload an asset"""
    click.echo(f"Uploading: {path}")


@cli.group()
def vlm():
    """VLM analysis commands"""
    pass


@vlm.command("models")
def list_models():
    """List available VLM models"""
    click.echo("Available VLM models...")


@vlm.command("analyze")
@click.argument("asset_id")
def analyze(asset_id: str):
    """Analyze an asset"""
    click.echo(f"Analyzing asset: {asset_id}")


def main():
    cli()


if __name__ == "__main__":
    main()
