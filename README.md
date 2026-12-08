# boxbench

One command to benchmark a Linux server. CPU, memory, disk and network in a single run, ending with a shareable report page that stays online for 24 hours.

Website: https://boxbench.co

```bash
curl -sL boxbench.co/run | bash
```

boxbench is a fork of [yet-another-bench-script](https://github.com/masonr/yet-another-bench-script) (YABS) by Mason Rowe. All benchmark logic comes from YABS. This fork adds the report page and the `--no-share` option.

## What it measures

| Group | Details |
|---|---|
| System | CPU model, cores, frequency, AES-NI, VM-x/AMD-V, RAM, swap, disk, distro, kernel, IPv4/IPv6, ISP and ASN |
| Disk | fio at 4k, 64k, 512k and 1m block sizes, random read/write mix 50/50, speed and IOPS |
| Network | iperf3 with 8 parallel streams, send and receive, IPv4 and IPv6 |
| CPU score | Geekbench 6 single-core and multi-core (Geekbench 4, 5 and 7 optional) |

## Usage

```bash
# full run, about 8 to 15 minutes
curl -sL boxbench.co/run | bash

# with flags
curl -sL boxbench.co/run | bash -s -- -r

# wget
wget -qO- boxbench.co/run | bash
```

- Needs `curl` or `wget`. If `fio` or `iperf3` is already installed, the local package is used. Otherwise YABS downloads static binaries.
- Linux x86_64 and aarch64. Root is not required.
- By default the script saturates the network port for about 20 seconds per iperf3 location. On low-bandwidth servers use `-r` (fewer locations) or `-i` (no network test).
- Windows users can run it under WSL 2.

## Options

| Flag | Description |
|---|---|
| `-r` | Reduced iperf3 locations (less bandwidth) |
| `-i` | Skip iperf3 |
| `-f` / `-d` | Skip fio disk test |
| `-g` | Skip Geekbench |
| `-n` | Skip network information lookup |
| `-b` | Prefer pre-compiled binaries over local fio/iperf3 |
| `-4` `-5` `-7` `-9` `-6` | Select Geekbench version |
| `-p <list>` | Custom iperf3 server list |
| `-j` | Print JSON result at the end |
| `-w <file>` | Write JSON result to a file |
| `-s <url>` | Send JSON result to another URL |
| `--no-share` | Do not publish the report page |
| `-h` | Show help |

Flags can be combined, for example `-fg` runs the network test only.

## Report page

When the run finishes, the script prints a link:

```
Report (valid 24 hours): https://report.boxbench.co/k3f9q2xa
```

- Each report has a random 8-character id. It is unlisted and marked `noindex`.
- It is deleted automatically after 24 hours.
- Append `.json` to the link for the raw result.
- The page shows system information, disk, iperf3 and Geekbench results.

What is sent: the JSON produced by YABS (hardware summary, benchmark numbers, ISP and ASN of the public IP). The report service does not store the IP address of the submitter. Use `--no-share` and nothing is uploaded.

## Repository layout

```
yabs.sh              benchmark script (served at boxbench.co/run)
report/server.py     report service, Python 3, no dependencies
report/nginx.conf.example
site/                landing page
bin/                 fio and iperf3 static binaries (from upstream)
```

## Self-hosting the report service

```bash
python3 report/server.py        # listens on 127.0.0.1:8097
```

| Endpoint | Behavior |
|---|---|
| `POST /api/submit` | JSON body up to 256 KB, returns `{"id": "...", "url": "..."}` |
| `GET /<id>` | Rendered report |
| `GET /<id>.json` | Raw result |

Put it behind nginx with TLS (see `report/nginx.conf.example`). Expired files are purged on each request. To point the script to your own instance, replace `report.boxbench.co` in `yabs.sh`.

## Credits and license

Based on [yet-another-bench-script](https://github.com/masonr/yet-another-bench-script) by Mason Rowe, with inspiration from bench.sh, nench.sh and ServerBench.

```
            DO WHAT THE FUCK YOU WANT TO PUBLIC LICENSE
                    Version 2, December 2004

 Copyright (C) 2019 Mason Rowe <mason@rowe.sh>

 Everyone is permitted to copy and distribute verbatim or modified
 copies of this license document, and changing it is allowed as long
 as the name is changed.

            DO WHAT THE FUCK YOU WANT TO PUBLIC LICENSE
   TERMS AND CONDITIONS FOR COPYING, DISTRIBUTION AND MODIFICATION

  0. You just DO WHAT THE FUCK YOU WANT TO.
```
