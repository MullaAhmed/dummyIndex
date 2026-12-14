# Proposal boundaries

- The host decides which knowledge is accepted. Hashes bind the reviewed bytes. They do not prove a lesson is true or a reported test ran.
- A verification state needs evidence identities. A bare checkbox does not establish verification. Live checks remain pending (`dummyindex/context/domains/proposals/closeout.py:157-160`, `dummyindex/context/domains/proposals/closeout.py:397-444`).
- Text units are checked within their durable target, so unrelated convention edits do not invalidate closeout. Removing or replacing an accepted unit needs a supersession reason. Fixtures keep exact content identity (`dummyindex/context/domains/proposals/closeout.py:167-187`).
- Receipt caps at 1 MB. Accepted text caps at 64 KiB per unit. Transfers cap at 100. Inventory caps at 2000 files (`dummyindex/context/domains/proposals/closeout.py:212-215`, `dummyindex/context/domains/proposals/closeout.py:260-261`, `dummyindex/context/domains/proposals/closeout.py:312`, `dummyindex/context/domains/proposals/retirement.py:85-86`).
- A process interruption can leave partial writes. The pending intent protects the workspace. Review the inventory and explicitly resume. Never assume completion. No user workspace is deleted by closeout (`dummyindex/context/domains/proposals/closeout.py:512-558`).
