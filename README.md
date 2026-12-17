# Net Drift Branch Engine

A version control engine for network device intent. Configurations live as data in branches, merge with a three way merge that reports conflicts, and are compared with what devices report to find drift. All configurations are made up and nothing connects to a device.

**Status: early scaffold.** The flatten and unflatten of nested configuration, the three way merge with conflicts, the drift report and the first property tests exist.

## The hard part

Merging has to be predictable. The result must not depend on which branch is called ours, a branch merged with itself or with its own base must come back unchanged, and a conflict must show both sides. Once history has many branches, the engine also has to find the right common ancestor, including criss cross merges.

## Planned scale

2,000 devices with 500 settings each, 10,000 commits, a merge in under 1 second and a drift report for the whole fleet in under 5 seconds. Python with only the standard library and its own append only commit log.

## Milestones

| # | Milestone | Hours (estimate) |
|---|---|---|
| 1 | Flatten, merge3, drift and property tests | 4 |
| 2 | Commit log with content hashes and branches | 5 |
| 3 | Common ancestor search and criss cross merges | 5 |
| 4 | Typed settings with rules and validation | 4 |
| 5 | Fleet drift report and ordered remediation plan | 4 |
| 6 | Generator of random histories and fleets | 4 |
| 7 | Performance work and benchmarks | 3 |
| 8 | Command line tool and a report page | 2 |

## Done when

- The merge is order independent on 10,000 random histories.
- A merged result never loses a change made on only one side.
- A fleet of 2,000 devices gets a drift report in under 5 seconds.
- Replaying the commit log rebuilds every branch exactly.

## Run

```
python3 -m unittest
```
