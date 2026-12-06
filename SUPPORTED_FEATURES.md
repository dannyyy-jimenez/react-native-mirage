# Fantom rendering coverage

These entries describe the upstream implementation at the pinned revision. Mirage's standalone build and fixture validation have separate status in [the build instructions](README.md).

| Feature | Milestone 0 boundary |
| --- | --- |
| Nested views, flexbox, absolute positioning | Fabric and Yoga compute geometry. Skia traverses mounted order. |
| Styled text | Bundled DejaVu Sans and Noto Color Emoji; shared Fantom measurement and painting. Native platform shaping, fallback and wrapping require calibration. |
| Custom fonts | Register a compatible font file before mount. The public fixture uses DejaVu Serif from the pinned JS dependency. |
| Borders and corner radii | Solid borders and rounded bounds. Native border effects require separate coverage. |
| Clipping and overflow | Rounded clipping of descendants for hidden overflow. Fixtures must explicitly cover visible overflow when relying on it. |
| Images | Local PNG files, PNG data URIs and Metro-registered local PNG assets. Supply an appropriate local fixture for network assets. Other formats, including remote SVG, are unsupported. |
| View transforms | Affine transforms are supported. Perspective and singular transforms have limited coverage. |
| Native visual effects | Elevation, platform shadows, native chrome and arbitrary native view managers are unsupported. |
| Safe-area context | Profile metrics, inset/frame hooks, a flexing app provider, and numeric physical-edge padding or margins. Dynamic platform inset events and native logical-edge or percentage parity remain unverified. |
| Native modules | The upstream OSS providers and explicitly documented fixture adapters define the boundary. An adapter that renders a placeholder must be identified as an approximation. |
| Scheduling and determinism | The sample captures synchronous mounted work after `runTask`. Pending asynchronous work, real-time animation and external data require fixture-controlled inputs and scheduling. |

Fantom's painter can omit unknown visual behavior. The wrapper propagates runtime exceptions and requires a screenshot file. It does not provide exhaustive per-property or per-view capability diagnostics. Coverage reports must retain unsupported fixtures and failures. [Upstream rendering documentation](https://github.com/react/react-native/blob/d1204acd5c8fce70bcb53c76dbf304a78fd22887/private/react-native-fantom/__docs__/rendering.md)
