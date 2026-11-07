import importlib.util
import io
from pathlib import Path
import tarfile
import stat


spec = importlib.util.spec_from_file_location(
    "powercockpit_intake", Path(__file__).parents[1] / "tools/powercockpit_intake.py")
intake_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(intake_module)


def archive(path, entries):
    with tarfile.open(path, "w") as stream:
        for name, kind, content in entries:
            member = tarfile.TarInfo(name)
            member.type = kind
            member.mode = 0o4755
            if kind == tarfile.SYMTYPE:
                member.linkname = content
                stream.addfile(member)
            else:
                data = content.encode()
                member.size = len(data)
                stream.addfile(member, io.BytesIO(data))


def test_readable_script_is_preserved_without_host_executable_bits(tmp_path):
    source = tmp_path / "media.tar"
    archive(source, [("bin/deploy", tarfile.REGTYPE, "#!/bin/sh\necho reference\n")])
    out = tmp_path / "output"
    out.mkdir()
    intake = intake_module.Intake(out, 10000)
    intake.unpack(source, out / "package")
    script = out / "package/bin/deploy"
    assert script.read_text() == "#!/bin/sh\necho reference\n"
    assert script.stat().st_mode & 0o7777 == 0o600
    assert intake.archives[0]["status"] == "unpacked"


def test_absolute_symlink_stays_metadata_and_cannot_redirect_writes(tmp_path):
    source = tmp_path / "media.tar"
    archive(source, [("escape", tarfile.SYMTYPE, "/etc"),
                     ("escape/reference", tarfile.REGTYPE, "readable")])
    out = tmp_path / "output"
    out.mkdir()
    intake = intake_module.Intake(out, 10000)
    intake.unpack(source, out / "package")
    assert not (out / "package/escape").is_symlink()
    assert (out / "package/escape/reference").read_text() == "readable"
    assert intake.members[0]["materialized"] is False


def test_parent_escape_is_reported_without_writing_outside_root(tmp_path):
    source = tmp_path / "media.tar"
    archive(source, [("../../escaped", tarfile.REGTYPE, "bad")])
    out = tmp_path / "output"
    out.mkdir()
    intake = intake_module.Intake(out, 10000)
    intake.unpack(source, out / "package")
    assert not (tmp_path / "escaped").exists()
    assert intake.archives[0]["status"] == "failed"


def test_expansion_budget_is_enforced(tmp_path):
    source = tmp_path / "media.tar"
    archive(source, [("large", tarfile.REGTYPE, "ten bytes!")])
    out = tmp_path / "output"
    out.mkdir()
    intake = intake_module.Intake(out, 4)
    intake.unpack(source, out / "package")
    assert intake.archives[0]["status"] == "failed"
    assert not (out / "package/large").exists()


def test_cpio_hardlink_alias_gets_content_stored_in_later_member(tmp_path):
    def member(name, data, inode=7):
        rawname = name.encode() + b"\0"
        fields = [inode, stat.S_IFREG | 0o644, 0, 0, 2, 0, len(data),
                  0, 0, 0, 0, len(rawname), 0]
        header = b"070701" + b"".join(f"{v:08x}".encode() for v in fields)
        return (header + rawname + b"\0" * (-(110 + len(rawname)) % 4)
                + data + b"\0" * (-len(data) % 4))
    payload = (member("module-alias", b"") + member("module-data", b"registration")
               + member("TRAILER!!!", b"", inode=0))
    out = tmp_path / "output"
    out.mkdir()
    intake = intake_module.Intake(out, 10000)
    intake.cpio(io.BytesIO(payload), out / "package")
    assert (out / "package/module-alias").read_bytes() == b"registration"
    assert (out / "package/module-data").read_bytes() == b"registration"
