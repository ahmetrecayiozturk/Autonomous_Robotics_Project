# ISTUN academic submission handoff

Fall 2026–2027 · CSE412 / BYM412 Robotics · Dr. Abdurrahman Bayrak
Istanbul Health and Technology University

| Deliverable | Filename |
| --- | --- |
| Technical report | `ISTUN_Technical_Report.pdf` |
| Editable presentation and PDF export | `ISTUN_Presentation.pptx` and `ISTUN_Presentation.pdf` |
| 15-minute presentation and five minutes of questions | [Timed speaker notes](ISTUN_Speaker_Notes.md) |
| Academic package | `ISTUN_Robotics_Autonomous_Object_Pushing.zip` |
| GitHub repository | [GitHub link file](GITHUB_LINK.txt) |
| Course video | [Video link file](VIDEO_LINK.txt) |
| Competition results | [Independent M08 acceptance](../artifacts/results/m08-final-acceptance.json) |

The academic package contains the student-number editions and complete source. The GitHub source branch carries the roster and speaking assignments without student numbers. The individual development-contribution entries in the report await the team's verification.

## Video and course upload

1. Export the students' real narrated recording at 5–10 minutes. Check the on-camera introduction from all three students, the identifiable team-member hostname, and the Gazebo/RViz, SLAM, Nav2 and autonomous competition segments.
2. If the graded cut accelerates any competition footage, display its actual playback rate on screen and state the original measured mission duration. Use the measurement from that specific recorded run. The preserved original benchmark MP4 remains a separate local artifact.
3. Upload the final student video as **Unlisted** on YouTube. Open the actual share URL while signed out, verify full playback and duration, and replace the pending text in `submission/VIDEO_LINK.txt` with that URL.
4. After any confirmed contribution edits, regenerate the academic documents. Run `python3 scripts/package-submission.py` again after updating the link. Confirm the archive passes `unzip -t submission/ISTUN_Robotics_Autonomous_Object_Pushing.zip` and the extracted checksum check.
5. Submit the academic ZIP, the report PDF, both presentation formats where supported, and the real video link in the university submission interface. If the interface has a repository field, use the link in `GITHUB_LINK.txt`. The GitHub repository is private. Arrange reviewer access if required.

The video was recorded separately according to the team. The uploaded URL and final playback duration are pending verification. [YouTube visibility settings](https://support.google.com/youtube/answer/157177)

## Regenerate the documents

Run from the repository root on Ubuntu. The dependency folder is local. The academic generator reads verified student numbers from the local academic metadata file. Presentation responsibilities and verified development contributions are separate inputs. Leave an unconfirmed contribution blank.

```bash
python3 -m pip install --target .runtime/deliverable-tools -r submission/source/requirements.txt
PYTHONPATH=.runtime/deliverable-tools python3 submission/source/build_report.py
PYTHONPATH=.runtime/deliverable-tools python3 submission/source/build_slides.py
libreoffice "-env:UserInstallation=file://$PWD/.runtime/lo-profile" \
  --headless --convert-to pdf --outdir submission submission/ISTUN_Presentation.pptx
python3 scripts/package-submission.py
```

See the [root build and run instructions](../README.md), the [validated environment and public compatibility recipe](../docs/REPRODUCIBILITY.md) and the [video workflow](video/ISTUN_Video_Production.md). The original M11 ZIP and GUI recording remain local backups. The old external checksum list applies to M11. The new ZIP contains its own `SHA256SUMS.txt`, verified from the extracted root with `sha256sum -c SHA256SUMS.txt`. [Clean ZIP validation log](../artifacts/logs/m12-archive-audit.log)
