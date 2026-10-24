# Pure standard-library crash investigation

Three fresh host processes ran the same bounded 20-second stress, using the retained CFPS initial/final public JSON and a synthetic nested container. They imported no application or third-party packages. `-S` disabled site hooks, `PYTHONPATH` was empty, and each report retains actual loaded-module paths, interpreter/stdlib/input hashes, code disassembly and process-generation receipts.

| Condition | Completed deepcopies | Result |
| --- | ---: | --- |
| Installed CPython 3.12.14, debug allocator | 13,516 | No reproduction |
| Installed CPython 3.12.14, default allocator | 15,550 | No reproduction |
| System CPython 3.14.4, debug allocator | 26,338 | No reproduction |

The third condition changes both Python version and build. It does not isolate a compiler or optimization effect. The installed runtime's actual `CONFIG_ARGS` include optimization, full LTO and BOLT. That is a measured build fact, not proof of an optimization bug. Astral documents that its install-only archives use their fastest available build configuration. [Primary build documentation](https://github.com/astral-sh/python-build-standalone/blob/main/docs/running.rst)

The CPython 3.12.14 `FOR_ITER` implementation calls the iterator type's next slot. Its string type has a separate iterator constructor and an empty next slot. Thus the reported GDB004 null call on a string type contradicts the expected valid-iterator stack state. This locates a violated runtime invariant; it does not establish whether the cause was interpreter code, native extension effects, earlier corruption or something else. [Exact-version evaluator source](https://raw.githubusercontent.com/python/cpython/v3.12.14/Python/generated_cases.c.h), [exact-version string type source](https://raw.githubusercontent.com/python/cpython/v3.12.14/Objects/unicodeobject.c)

No minimal pure-stdlib reproducer was obtained here. These passing processes do not identify or repair the original crash. The original failed suites and GDB captures remain authoritative failures. A useful next discriminator would add native imports one group at a time to this same stress, without importing the application or executing a kernel, and retain any failure separately.
