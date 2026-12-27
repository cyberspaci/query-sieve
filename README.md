# query-sieve

A small, dependency-free Python 3 command-line tool for removing **only the query parameter names you choose** from absolute HTTP(S) URLs. It works locally on URL text and makes no network requests.

This is a targeted text-cleanup helper, not a universal tracker detector or privacy guarantee. Tracking keys vary by site; nothing is removed unless you name it with `--remove`.

## Requirements

- Python 3.10 or newer
- No third-party packages

## Use

Pass one or more URLs as arguments:

```sh
python3 query_sieve.py --remove utm_source --remove ref \
  'https://store.example/items/42?color=blue&utm_source=mail&ref=weekly#reviews'
```

Output:

```text
https://store.example/items/42?color=blue#reviews
```

Or pipe one URL per line:

```sh
printf '%s\n' 'https://example.test/?utm_source=mail&item=42' \
  | python3 query_sieve.py --remove utm_source
```

By default, names match exactly and case-sensitively. Use `--ignore-case` for case-insensitive matching:

```sh
python3 query_sieve.py --ignore-case --remove utm_source 'https://example.test/?UTM_SOURCE=x&keep=1'
```

The query key is percent-decoded (and `+` is treated as a space) for matching. Retained query fields stay in their original spelling and order; duplicate keys, blank values, fragments, and unrelated fields are preserved. Malformed UTF-8 keys are left untouched rather than guessed. Invalid or non-HTTP(S) URLs are rejected, and a batch prints no partial output if any URL is invalid.

## Examples

See [`sample.txt`](sample.txt) for a synthetic example. Do not paste sensitive URLs into shared logs: query strings can contain secrets or personal data.

## Tests

Run the standard-library test suite from this directory:

```sh
python3 -m unittest -v
```

## Scope and limits

- Only explicitly named query keys are removed; the tool does not maintain a tracker list or infer which keys are tracking.
- URL fragments are not query parameters and are preserved.
- This is not a URL validator beyond basic absolute HTTP(S) structure, and it does not guarantee privacy, safety, or removal of every tracking identifier.
- The program only transforms the supplied text; it never fetches, opens, or follows a URL.

## License

MIT; see [`LICENSE`](LICENSE).
