"""`super-ui init` on a fresh `django-admin startproject`, and the management commands."""
import subprocess
import sys
from pathlib import Path

import pytest
from django.core.management import call_command

from super_ui import cli

ROOT = Path(__file__).resolve().parent.parent


def _startproject(tmp_path):
    subprocess.run([sys.executable, "-m", "django", "startproject", "site_one", str(tmp_path)], check=True)
    return tmp_path


def test_init_wires_a_fresh_project_and_is_idempotent(tmp_path, capsys):
    project = _startproject(tmp_path)
    assert cli.main(["init", "--project", str(project), "--yes", "--name", "Site One"]) == 0
    settings = (project / "site_one" / "settings.py").read_text()
    urls = (project / "site_one" / "urls.py").read_text()
    apps = settings[settings.index("INSTALLED_APPS"):settings.index("]", settings.index("INSTALLED_APPS"))]
    assert apps.index("'super_ui'") < apps.index("'django.contrib.admin'")
    assert "SUPER_UI = {" in settings and "'Site One'" in settings
    assert "    path('admin/', include('super_ui.urls')),\n    path('admin/', admin.site.urls)," in urls
    assert "from django.urls import path, include" in urls
    assert (project / "site_one" / "settings.py.bak").exists()

    changes, manual = cli.plan(project)
    assert not any(change.changed for change in changes) and not manual

    # The wired project starts and serves the admin in the console style.
    env = {"PYTHONPATH": f"{ROOT / 'src'}:{project}", "DJANGO_SETTINGS_MODULE": "site_one.settings", "PATH": "/usr/bin:/bin"}
    check = subprocess.run([sys.executable, "manage.py", "check"], cwd=project, env=env, capture_output=True, text=True)
    assert check.returncode == 0, check.stderr
    script = (
        "import django; django.setup();"
        "from django.test.utils import setup_test_environment; setup_test_environment();"
        "from django.test import Client; from django.core.management import call_command;"
        "call_command('migrate', verbosity=0);"
        "from django.contrib.auth.models import User; u=User.objects.create_superuser('a','a@x.io','p');"
        "c=Client(); c.force_login(u); r=c.get('/admin/');"
        "assert r.status_code==200, r.status_code; assert b'aui-rail' in r.content; print('ok')"
    )
    served = subprocess.run([sys.executable, "-c", script], cwd=project, env=env, capture_output=True, text=True)
    assert served.stdout.strip().endswith("ok"), served.stderr


def test_init_moves_super_ui_above_the_admin(tmp_path):
    project = _startproject(tmp_path)
    settings_path = project / "site_one" / "settings.py"
    text = settings_path.read_text().replace("'django.contrib.staticfiles',", "'django.contrib.staticfiles',\n    'super_ui',")
    settings_path.write_text(text)
    changes, _ = cli.plan(project)
    after = changes[0].after
    block = after[after.index("INSTALLED_APPS"):after.index("]", after.index("INSTALLED_APPS"))]
    assert block.count("'super_ui'") == 1 and block.index("'super_ui'") < block.index("'django.contrib.admin'")


def test_init_leaves_computed_settings_alone(tmp_path):
    project = _startproject(tmp_path)
    settings_path = project / "site_one" / "settings.py"
    text = settings_path.read_text().replace("INSTALLED_APPS = [", "INSTALLED_APPS = BASE_APPS + [", 1)
    settings_path.write_text("BASE_APPS = []\n" + text)
    changes, manual = cli.plan(project)
    assert any("INSTALLED_APPS is not a plain list" in line for line in manual)
    assert "'super_ui'" not in changes[0].after.split("SUPER_UI = {")[0]


@pytest.mark.django_db
def test_eject_and_build_input(tmp_path, capsys, settings):
    call_command("super_ui_eject", "admin/login.html", "--to", str(tmp_path))
    copied = (tmp_path / "admin" / "login.html").read_text()
    assert copied.startswith("{# super_ui eject")
    settings.TEMPLATES = [{**settings.TEMPLATES[0], "DIRS": [tmp_path]}]
    from django.core.checks import run_checks

    assert "super_ui.W002" not in {m.id for m in run_checks()}
    call_command("super_ui_build_css", "--print-input")
    source = capsys.readouterr().out
    assert "example/shop/templates" in source and "/super_ui/templates" in source and '@source "../' not in source


@pytest.mark.django_db
def test_doctor_runs(capsys):
    call_command("super_ui_doctor")
    out = capsys.readouterr().out
    assert "super_ui comes before django.contrib.admin" in out and "no problems" in out


# ------------------------------------------------------------------ docs for agents
def test_docs_prints_the_reference_and_the_design_system(capsys):
    from super_ui.cli import main

    assert main(["docs"]) == 0
    assert "reference for coding agents" in capsys.readouterr().out
    assert main(["docs", "--design"]) == 0
    assert "<!-- tokens:start -->" in capsys.readouterr().out
    assert main(["docs", "--path"]) == 0
    assert capsys.readouterr().out.strip().endswith("REFERENCE.md")


def test_skill_installs_the_docs_and_points_agents_md_at_them(tmp_path, monkeypatch, capsys):
    from super_ui.cli import AGENTS_START, main

    monkeypatch.chdir(tmp_path)
    (tmp_path / "AGENTS.md").write_text("# Project\n\nRun the tests with pytest.\n")
    for _ in range(2):  # a second run replaces the block instead of adding another
        assert main(["skill", "--agents-md"]) == 0
    folder = tmp_path / ".claude" / "skills" / "django-super-ui"
    assert sorted(p.name for p in folder.iterdir()) == ["DESIGN.md", "REFERENCE.md", "SKILL.md"]
    assert (folder / "SKILL.md").read_text().startswith("---\nname: django-super-ui\n")
    agents = (tmp_path / "AGENTS.md").read_text()
    assert agents.startswith("# Project") and agents.count(AGENTS_START) == 1 and "super-ui docs" in agents
