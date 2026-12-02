# yelp-tools 42.1-3 cross-build adaptation

- Run `9c210c4b` dep-waited on `python3-lxml:powerpcspe` and `python3:powerpcspe`.
- `yelp-tools` is a pure build/doc toolset; qualifying `python3:any` and `python3-lxml:native` resolves both from the build architecture.
