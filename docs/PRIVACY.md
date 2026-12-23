# Privacy and contributions

[Home](../README.md)

The simulator draws synthetic charts in the browser. The QEMU tests generate temporary inputs. You can run the examples with the camera disconnected and without sharing any personal files.

The Phase 15 monitor can also open personally supplied clips. It serves reduced frames and preview audio on the loopback interface. Other users on the same computer could access that service while it runs. Use a trusted computer, stop it with Ctrl+C when finished, and keep all take directories and local manifests private. The viewer holds imported LUTs in memory.

## Before testing

1. Use a separate working copy. Keep the camera disconnected and your original files outside the public repository.
2. Use tools from sources you trust. Review the code before running it and run the tests as an ordinary user.
3. The simulator tries to save settings and custom lookup tables in browser storage. On a shared computer, use a temporary browser profile and clear the page data afterward.

## Before submitting a report or change

1. Reproduce the issue with color bars or the grayscale ramp. Include the operating system, tool versions, steps to reproduce, expected result and actual result.
2. Share only short excerpts you have reviewed. Remove usernames, email addresses, local paths, access keys, serial numbers, location data and device identifiers.
3. Leave out firmware, memory dumps, calibration data, photos, video, audio, proprietary LUTs and complete logs. Inspect screenshots for personal details before sharing them.
4. Review the file list with `git status --short`. Stage only the intended files, then inspect their contents with `git diff --cached`. Ignore rules cannot detect secrets inside text files.
5. If a commit contains confidential information, keep that history private. Prepare a clean copy and review it again. If a credential has already been published, revoke it before working on removal.

Preserve existing license notices in source files. Only contribute third-party code or assets if you have permission to distribute them.
