# Hosted benchmark audio

Each archive contains the approved listening previews for one instrument and a playback index. The filenames encode a content digest. Only the listening edition of the Pages build uses these files. The raw WAV takes and the full comparison workspace stay outside the site.

The index pins the measured VST3 binary, scoring protocol and validation inventory. After changing a plug-in, render both reports, review the new MP3s and obtain clearance for the specific recordings before preparing a replacement. For example, from the documentation checkout with sibling instrument repositories available, run

```sh
uv run tools/pages/package_listening.py Chispa
uv run tools/pages/build.py Pulso --art ../Art --listening
uv run tools/pages/check.py Pulso --listening
```

Review the archive diff together with the updated scores, then pin the new builder revision in the instrument's Pages workflow. The Pages job reads only the named previews. It has no access to the local recordings.
