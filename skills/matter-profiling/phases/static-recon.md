### Phase: static recon (session {{session_number}})

Map the app before operating it. Work from the code and the phones' stored
data; do not change the testbed in this phase.

1. Read the vendor notes and the briefing below.
2. **Cloud API client** (`app-code.md` in the tool guides). Find how the app talks to
   its cloud: base URLs, the request builder, authentication, signing and
   encryption (headers, encrypted bodies, nonces). Then find every endpoint
   related to Matter or to home sharing. For each
   endpoint record what `cloud-api.md` asks for, as far as code shows it.
3. **CHIP SDK use** (code, plus the APK's native libraries and any plugins
   the app downloads). Find
   - the SDK version and how it is packaged (Java/Kotlin wrapper, `.so` names);
   - where the app commissions devices, and whether the phone or something
     else (cloud, hub) issues the device's NOC (look for the NOC chain issuer
     callback and CSR handling);
   - `CaseAdminSubject` / CATs it sets, ACL writes, OpenCommissioningWindow,
     RemoveFabric;
   - where the controller's key pair and the IPK come from.
4. **App storage, from the code only.** The apps have done little Matter
   work yet, so what their storage holds now says little; it is examined
   during scenario exploration. Find in the code where Matter material is kept
   (the CHIP key-value store, vendor SharedPreferences, databases or files,
   Android Keystore aliases) and record the locations in `app-data.md` as
   **code**. Then take a storage baseline of both phones
   (`app-storage.md` in the tool guides, *Snapshots*) so that later changes can be
   compared; do not analyze its content yet.
5. Write `cloud-api.md`, `chip-sdk.md` and `app-data.md` from the templates.
   Mark facts as **code** unless you saw them at run time. Under the
   journal's *Open questions*, list what the scenario-explore phase should
   confirm at run time and the questions that only varying a request could
   answer (candidates for boundary exploration).

End with `phase_done` once the three drafts cover the app's Matter and sharing
code paths; use `continue` if a large part remains and another session should
carry on.
