# Addendum to the causes protocol (post hoc)

This addendum was written after the first classification pass, so it is labeled
post hoc. It does not change any category or stage definition; it clarifies two
build-failure strings that the original pattern list did not spell out.

- `Failed to build ... when getting requirements to build wheel` and
  `Encountered error while generating package metadata` are matched as
  **package build failure**, before the VCS/local-path rule.
- Under the original literal list, those lines fell under VCS/local-path (when
  they contained `file://`) or other.

Previous protocol hash:
`83f7d76d5359a3366a021a1f9d637152b33c3ef904d987856acdc3b6b399e325`.
