# GameServerModule: the server module for every game

The mailbox server of BackpackAdventures (send, list, claim, recall mails) under a name of no game. The code is the same: `GameServerModule.csproj` compiles the files of `CloudCodeModule/BackpackAdventuresModule~`, so a fix there reaches both.

| Game | Module |
|---|---|
| BackpackAdventures (live) | `BackpackAdventuresModule`. Do not rename: the players' apps call it by this name |
| Every other game | `GameServerModule` |

Left out here: `PlayerEcho` and `GiftMail`.

## A new game

1. Unity Cloud: create the environments `testing` and `production` in the game's project.
2. Give the studio's deploy service account these project roles on it: `Cloud Code Editor`, `Unity Environments Viewer`.
3. Add the game to `.github/workflows/deploy-shared.yml`, then run **Actions > Deploy shared module**: `testing` first, then `production`, each with `dry-run` on and then off. The same from a machine:
   ```
   python3 SharedModule/deploy.py --project <cloudProjectId> --env testing --key-file <file> --dry-run
   ```
4. In the game, call the module `GameServerModule`.
5. Sparkore Hub > the game's project > Player support > Settings: module `GameServerModule`, function `SendUserMail`.
6. Send a mail with a gift to a test player and claim it in the game.

Each project and environment keeps its own mails and players: games do not share data.

One service account serves every game: its key is in the secrets `UGS_DEPLOY_KEY_ID` and `UGS_DEPLOY_SECRET_KEY` of this repo. Give it no other role than the two above.

`.github/workflows/deploy.yml` is for BackpackAdventures only and does not deploy this folder.
