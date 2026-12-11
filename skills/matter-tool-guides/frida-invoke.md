# Calling app code with Frida

To send a cloud request the UI does not offer, or with changed parameters,
let the app make it: call its own code with Frida, so that its
authentication, signing and encryption apply as usual. Read `frida.md` first
(attaching, running non-interactively, stability).

## Find what to call

Start from the request: its path or RPC name in `cloud-api.md` or in the
captured traffic, and the `class#method` that builds it. Call the app's own
method for that request with your arguments.

## Use

```javascript
Java.perform(() => {
  const Provider = Java.use('com.example.MatterCloudRepositoryProvider');
  const repo = Provider.INSTANCE.value.get();      // Kotlin object: .INSTANCE.value
  const result = repo.getFamilyCac('12345');
  console.log(JSON.stringify(result.toString()));
});
```

- Static methods: `Java.use(cls).method(...)`. A live instance:
  `Java.choose(cls, {onMatch(o) {...}, onComplete() {}})`. A new object:
  `Java.use(cls).$new(...)`.
- Run with `frida -D <serial> -p <pid> -l call.js -q -t 30 -o work/<file>.out`
  and print what you need with `console.log`.

## Evidence

Keep each script and its output in `evidence/` (control call and changed
calls), and write in the document which field was changed from what to what,
as which account, and what came back.
