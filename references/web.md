# Browser front end

Whether a tool has a browser front end, and whether its pages are rendered on
the server or built as an application in the browser, is the decision of the
project. These rules hold for both. `interface.md` holds the rules for states,
keys and wording, and `api.md` the rules for the server.

## Delivery

- **WEB-1** A page MUST NOT load anything from another server. Scripts, styles, fonts
  and icons are in the package. The tool works with no route out.
- **WEB-2** The front end MUST be in `web/` of its capability: templates,
  static files, and the routes that serve pages.
- **WEB-3** Where the front end has a build step, the built files MUST be
  committed and shipped in the wheel. An installation needs no Node.
- **WEB-4** With a build step, a test MUST prove that each file the page
  names exists, and CI MUST build again and fail on a difference.
- **WEB-5** A page MUST get its data from the API of the capability, or from
  the function that the API calls. It has no second way to the data.
- **WEB-6** Static files MUST be served so that a new version of the tool is
  not hidden by the cache of the browser.

## Interaction

- **WEB-10** The keyboard and the pointer MUST be one interface. A control
  runs its action through the table that the key handler uses, and shows its
  key from that table (`UI-21`).
- **WEB-11** A state that the user would want to keep or share (the filter,
  the sort order, the open record) MUST be in the URL.
- **WEB-12** A page that is rendered on the server SHOULD work without
  script for reading and filtering. A toggle is a form control.
- **WEB-13** A list that is refreshed MUST keep the position of the cursor,
  the scroll position and the open record.
- **WEB-14** Every dialog MUST come from one function and have one frame: a
  title, a body, and one primary action.
- **WEB-15** The layout MUST be fixed regions that scroll on their own.
  `position: sticky` with a pixel offset is not used; it breaks when a region
  above changes its height.

## Look

- **WEB-20** Colours MUST be tokens that are named by meaning, one block per
  theme, at the top of the stylesheet. No rule below the tokens has a literal
  colour, and a test proves it.
- **WEB-21** A light and a dark theme MUST exist. The default follows the
  setting of the system.
- **WEB-22** These token names SHOULD be used:

| Token                         | Meaning                                              |
| ----------------------------- | ---------------------------------------------------- |
| `--surface`, `--surface-2`    | The page, and a region set apart from it.            |
| `--ink`, `--ink-2`, `--ink-3` | Text: normal, secondary, dim.                        |
| `--rule`                      | Lines between regions.                               |
| `--key`                       | The one accent: position, focus, the primary action. |
| `--ok`, `--warn`, `--bad`     | A state of a thing. Not decoration.                  |
| `--mark`                      | A marked item.                                       |

- **WEB-23** A test MUST compute the contrast of every text token on every
  surface, in both themes, against 4.5:1.
- **WEB-24** There MUST be one accent colour. A colour that states a fact
  (`--ok`, `--warn`, `--bad`) is not used for emphasis.
- **WEB-25** Regions SHOULD be separated with rules, not with fills, as in
  the terminal interface. A tool then looks like the same tool in both.
- **WEB-26** Each control MUST have a visible focus state and a label that a
  screen reader can read.
