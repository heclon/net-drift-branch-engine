# Architecture

Planned design. `netdrift/model.py` exists today.

```
nested device intent -> flatten -> path to value maps
                                      |
   branch A ----\                     |  three way merge against the common base
                 >-- merge3 ----> merged intent + conflict list
   branch B ----/                     |
                                      v
         reported device state -> drift report (missing, unexpected, changed)
```

- Intent is data. Nothing here connects to a device, and all configurations are made up.
- A conflict keeps the base value and lists both sides, so the result never depends on which side is called ours.
- The merge is order independent, and merging a branch with itself or with the base returns that branch.
- Branch history, a commit graph and the lowest common ancestor are the next layer on top of `merge3`.
