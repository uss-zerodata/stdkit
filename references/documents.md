# Project documents

## Documents

- **DOC-1** A project MUST have these files, and each has one reader:

| File        | Reader        | Content                                                     |
| ----------- | ------------- | ----------------------------------------------------------- |
| `README.md` | Users         | What the tool does, installation, usage.                    |
| `AGENTS.md` | Coding agents | See DOC-2. The one guide for agents.                        |
| `CLAUDE.md` | One agent     | One line that points to `AGENTS.md`. No content of its own. |

- **DOC-2** `AGENTS.md` MUST NOT repeat the standard. It contains what is
  specific to the project, under these headings and in this order:

| Heading      | Content                                                                                                        |
| ------------ | -------------------------------------------------------------------------------------------------------------- |
| What this is | A few lines.                                                                                                   |
| Standard     | The version that the project follows, and the rules it does not meet (see `README.md` of the standard).        |
| Constraints  | What must hold in every change (for example: data does not leave the machine).                                 |
| Commands     | The command tree.                                                                                              |
| Layout       | One line per module.                                                                                           |
| Invariants   | What breaks without a sign, and the test that guards each.                                                     |
| Landmines    | Faults that were made once, and how to avoid them.                                                             |
| Decisions    | What the standard leaves to the project: the TUI pattern, the kind of browser front end, the network exposure. |

- **DOC-3** `AGENTS.md` SHOULD be correct before it is complete. Advice that
  does not hold any more is deleted. Where it disagrees with the code, the
  code wins and the file is corrected in the same change.
- **DOC-4** The usage part of `README.md` SHOULD be checked against the
  command tree in each change that touches a command.
- **DOC-5** The reference of the settings in a document MUST be generated
  from the model (`CFG-13`).
