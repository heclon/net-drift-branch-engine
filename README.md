# Net Drift Branch Engine

A version control engine for network device intent. Configurations live as data in branches, merge with a three way merge that reports conflicts, and are compared with what devices report to find drift. All configurations are made up and nothing connects to a device.

**Status: early scaffold.** The flatten and unflatten of nested configuration, the three way merge with conflicts, the drift report and the first property tests exist.

## Requirements

Python 3.9 or newer. The project uses only the standard library, so no packages are installed and no virtual environment is needed.

## Install

Clone the repository and move into it. Every command in this file runs from the repository root.

```
git clone https://github.com/heclon/net-drift-branch-engine.git
cd net-drift-branch-engine
python3 --version
```

There is nothing else to install.

## Usage

There is no command line tool yet, so the engine is used as a library. This example merges two edits made on separate branches and reports how the result differs from the starting configuration.

```
python3 - <<'EOF'
from netdrift.model import flatten, merge3, drift

base = flatten({"hostname": "r1", "interfaces": {"eth0": {"mtu": 1500}}})
ours = {**base, "interfaces/eth0/mtu": 9000}
theirs = {**base, "hostname": "core1"}
merged, conflicts = merge3(base, ours, theirs)
print(merged)
print(conflicts)
print(drift(merged, base))
EOF
```

Output:

```
{'hostname': 'core1', 'interfaces/eth0/mtu': 9000}
[]
[{'path': 'hostname', 'kind': 'changed', 'intended': 'core1', 'actual': 'r1'}, {'path': 'interfaces/eth0/mtu', 'kind': 'changed', 'intended': 9000, 'actual': 1500}]
```

Both edits survive, there are no conflicts, and the drift report lists the two settings that differ from the base.

## Run the tests

The tests use `unittest` from the standard library.

```
python3 -m unittest                      # all tests
python3 -m unittest -v                   # all tests, one line per test
python3 -m unittest tests.test_model     # one test file
```

## Project layout

```
netdrift/model.py     flatten, unflatten, three way merge and drift report
tests/test_model.py   unit tests and random property tests
ARCHITECTURE.md       components and design decisions
```

## The hard part

Merging has to be predictable. The result must not depend on which branch is called ours, a branch merged with itself or with its own base must come back unchanged, and a conflict must show both sides. Once history has many branches, the engine also has to find the right common ancestor, including criss cross merges.

## Planned scale

2,000 devices with 500 settings each, 10,000 commits, a merge in under 1 second and a drift report for the whole fleet in under 5 seconds. Python with only the standard library and its own append only commit log.

## Roadmap

Eight sessions. Each entry says what gets built and how it is checked.

### 1. Flatten, three way merge, drift and property tests

Done. Nested configuration is flattened to dotted keys, merged with a three way merge that keeps the base value on a conflict, and compared with device state to report drift. Property tests check that the merge does not depend on which side is called ours.

### 2. Commit log with content hashes and branches

A commit stores its parent ids, a flattened snapshot of the configuration and a message. Its id is the SHA-256 of that content in canonical JSON, with no timestamps, so the same content always gives the same id. The log is an append only file with one JSON record per line. Branches are records in the same file that move a name to a commit. Loading the file verifies the chain of hashes and drops a last line cut short by a crash. Tests cover stable ids, detection of a changed byte, recovery from a truncated file, and a replay that rebuilds every branch exactly on random histories.

### 3. Common ancestor search and criss cross merges

A merge needs a base, and with many branches the right base is the best common ancestor in the commit graph. The engine will search the graph for it. When two equally good ancestors exist, as in a criss cross merge, it merges those ancestors first into a temporary base and uses that, choosing the order by commit id so the result never depends on the sides. Tests use known criss cross shapes and random graphs, and check that swapping the sides gives the same result and that merging a branch with its own ancestor changes nothing.

### 4. Typed settings with rules and validation

Settings get types declared in a schema: integers with a range, enumerations, strings with a pattern, booleans and lists. Rules can tie settings together, for example a feature that requires another setting to be present. Every commit and every merge result is validated, and a merge that produces an invalid combination is reported as a conflict with the broken rule named. The schema file itself is checked with a contract before it is used. Tests cover invalid values, rule violations and merges that are clean line by line but invalid as a whole.

### 5. Fleet drift report and an ordered remediation plan

The engine compares the intended configuration of every device on a branch with the state reported for it, read from generated files. It produces a report per device and per setting, and a remediation plan: the list of changes that bring a device to its intent, ordered so that a setting is changed after the settings its rules depend on. The order is deterministic. Tests apply the plan to the reported state and check that the result equals the intent.

### 6. Generator of random histories and fleets

A seeded generator builds random histories with branches, commits, merges and criss cross shapes, and random fleets with a share of devices that have drifted. The same seed always gives the same data, so a failing case can be replayed from its seed. The property tests of earlier sessions move to this generator and run on 10,000 histories.

### 7. Performance work and benchmarks

The target is a fleet of 2,000 devices with 500 settings each and a log of 10,000 commits, with a merge under 1 second and a fleet drift report under 5 seconds. The work starts with a profile, then removes the costly steps, likely repeated copies of snapshots and repeated flattening. A benchmark script prints timings and stays in the repository. The property tests run again after each change to show that the results did not change.

### 8. A command line tool and a report page

A command line tool works on a log file with commands to initialize, commit, branch, merge, report drift and print a remediation plan. A second command writes the drift report as one static HTML page, with no server and no network. The output is deterministic, so tests call the tool with fixed arguments and compare its output with expected files.

## Done when

- The merge is order independent on 10,000 random histories.
- A merged result never loses a change made on only one side.
- A fleet of 2,000 devices gets a drift report in under 5 seconds.
- Replaying the commit log rebuilds every branch exactly.
