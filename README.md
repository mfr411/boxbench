# boxbench

Benchmark a Linux server with one command. CPU, disk, network and Geekbench in a single run, ending with a result page that stays online for 24 hours.

**https://boxbench.co**

```bash
curl -sL boxbench.co/run | bash
```

```
boxbench 1.0  boxbench.co

# system
  cpu       Intel Xeon E5-2699 v3 @ 2.30GHz
  ram       1.9 GiB
  disk      19.6 GiB

# disk  fio random 50/50, /dev/sda1
  block          read        write     iops r     iops w
  4k        412 MB/s     398 MB/s       103k       99k

# speedtest.net
  region    server                          download       upload      ping
  Singapore Hostinger, Singapore            430.0 Mbps    96.0 Mbps   14.7 ms

# iperf3 ipv4
  provider    location                          send         recv      ping
  Clouvider   London, UK (10G)              1.61 Gbps    2.39 Gbps   165 ms

# report
  https://report.boxbench.co/k3f9q2xa  (24 hours)
```

Sample values for illustration. boxbench is a fork of [yet-another-bench-script](https://github.com/masonr/yet-another-bench-script) by Mason Rowe. The benchmark logic comes from there. This fork changes the output format and adds the result page.

## Requirements

- Linux, x86_64 or aarch64
- `curl` or `wget`
- Root is not needed
- About 8 to 15 minutes. The network test uses as much bandwidth as the port allows for roughly 20 seconds per location.

## What it measures

| Group | Details |
|---|---|
| System | CPU, cores, AES-NI, VM-x, RAM, swap, disk, distro, kernel, virtualization, IPv4/IPv6, ISP and ASN |
| Disk | fio random read/write 50/50 at 4k, 64k, 512k and 1m. Speed and IOPS |
| Network | iperf3 send and receive, ping, IPv4 and IPv6, against public servers |
| Speedtest | speedtest.net download, upload and ping to one random server each in Indonesia, Singapore, USA, Europe and Africa |
| CPU score | Geekbench 6 single-core and multi-core. Versions 4, 5 and 7 are optional |

If `fio` or `iperf3` is installed, the local copy is used. Otherwise a static binary is downloaded.

## Options

Pass options after `bash -s --`:

```bash
curl -sL boxbench.co/run | bash -s -- -r
```

| Flag | Description |
|---|---|
| `-r` | fewer iperf3 locations (less bandwidth) |
| `-i` | skip iperf3 |
| `-f` `-d` | skip disk test |
| `-g` | skip Geekbench |
| `-n` | skip network info lookup |
| `-t` | skip speedtest.net |
| `-b` | prefer downloaded binaries over local fio/iperf3 |
| `-4` `-5` `-6` `-7` `-9` | choose Geekbench version (`-9` runs 4 and 5) |
| `-p <list>` | custom iperf3 server list |
| `-j` | print the JSON result |
| `-w <file>` | write the JSON result to a file |
| `-s <url>` | send the JSON result to your own URL |
| `--no-share` | do not publish the result page |
| `-h` | help |

Flags can be combined. For example `-fg` runs the network test only.

## Result page

At the end of a run the script prints a link:

```
# report
  https://report.boxbench.co/k3f9q2xa  (24 hours)
```

- Each page has a random 8 character id and is not listed anywhere (`noindex`).
- It is deleted after 24 hours.
- Add `.json` to the link for the raw result.

The upload contains the JSON result: hardware summary, benchmark numbers, and the ISP and ASN of the public IP. Use `--no-share` to upload nothing.

## Repository

| Path | Purpose |
|---|---|
| `boxbench.sh` | the benchmark script, served at `boxbench.co/run` |
| `report/server.py` | result page service, Python 3 standard library only |
| `report/nginx.conf.example` | nginx config used in production |
| `site/` | landing page |
| `bin/` | scripts that build the fio and iperf3 binaries (see `bin/README.md`) |

## Run your own result page

```bash
python3 report/server.py        # listens on 127.0.0.1:8097
```

| Endpoint | Behavior |
|---|---|
| `POST /api/submit` | JSON body up to 256 KB, returns the page id and URL |
| `GET /<id>` | result page |
| `GET /<id>.json` | raw result |

Put it behind nginx with TLS, using `report/nginx.conf.example` as a starting point. Result files are stored in `/srv/boxbench-report/data` and expire after 24 hours. To use your own host, change `report.boxbench.co` in `boxbench.sh`.

## Credits and license

Based on [yet-another-bench-script](https://github.com/masonr/yet-another-bench-script) by Mason Rowe, which draws on bench.sh, nench.sh and ServerBench. Released under the WTFPL, see [LICENSE](LICENSE).
