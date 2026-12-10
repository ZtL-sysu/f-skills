# Figure 1 overview and framework standard

Read the complete current draft and the accepted method evidence. State the one mechanism the reader should understand from Figure 1. Draw the verified inputs, central operation, outputs, and only the connections needed to explain that contribution. Write down the intended reading path, panel roles and exact labels before generating.

Use the image-generation capability available in the current runtime. Prefer the active model's native image tool when it can produce the required diagram, or use a configured image tool appropriate for scientific labels and reference-image conditioning. Record the actual tool/model when exposed, prompt, reference inputs and accepted output in Figure 1 evidence. Resolve tool availability at execution time. Nature skills remain the route for quantitative plots. Figure 1 uses image generation. If no suitable image tool is available, record a blocker for the applicable Figure 1 gate.

## Composition learned from the gallery

Use the [Top-Conf Figure Gallery](https://topconf-paper-figure-gallery.cn/) to find relevant examples. Inspect the original figures and choose the composition that best explains the paper's actual mechanism. Record which visual rule transferred and why. Draw original content and use examples for layout reasoning.

- **Pipeline or worked example.** [HuggingGPT, Figure 1](https://openreview.net/pdf/64b3f109074d26006367a3456f7c4f658a8db9b8.pdf#page=2) makes a multistage system concrete by tracing a single request to visible outputs. Use one verified case when a generic chain of blocks would obscure what changes.
- **Contrast and branch structure.** [Tree of Thoughts, Figure 1](https://openreview.net/pdf?id=5Xc1ecxO1h#page=2) keeps comparable inputs and outputs aligned across panels, letting branching and exploration carry the main difference. Use a shared visual grammar for genuine comparisons.
- **Conceptual or interface overview.** [SWE-agent, Figure 1](https://proceedings.neurips.cc/paper_files/paper/2024/file/5a7c947568c1b1328ccc5230172e1e7c-Paper-Conference.pdf#page=2) isolates the interface as the scientific focus. Give the novel operation visual priority and leave detailed internals for the Methods or a separate mechanism figure when needed.

## Visual and scientific acceptance

- Preserve the author's reference style where provided. The default is a wide white canvas with restrained pastels, thin consistent strokes, rounded module blocks, direct arrows and meaningful technical glyphs. Use a left-to-right 4–5 column pipeline with short uppercase headers when the method fits that structure. Aligned panels, role lanes or one focused inset are valid when they make the mechanism easier to follow.
- Keep module, arrow and label meanings consistent. Use color and line styles for real roles, distinguish auxiliary from main paths, and provide a compact legend for encodings that need explanation. Retain a bottom legend when the author reference calls for it. Use spacing and hierarchy to identify the main path at final print size.
- Default to zero displayed equations. Permit at most one short verified expression when the central mechanism cannot be communicated adequately with a label or graphic. Short variable names and tensor dimensions on arrows may stay if they aid reading. Place derivations, loss terms, and full definitions in the text.
- Allow visible text for verified inputs, outputs, modules, variables, tensor dimensions, training/inference relations and evaluation conditions. Exclude prompt text, production stages, skill names, file paths and audit markings. Match spelling, capitalization and arrows to the approved labels and method.
- Caption the scientific transformation and what the reader should learn. Insert the figure near its first substantive interpretation. Apply independent review to both the raster and the actual embedded figure at publication size. Check content and arrow fidelity, crop, contrast, typographic legibility, equation limit, and caption alignment. Save an inventory of visible text and displayed expressions as measurement evidence. The reviewer verifies that inventory against the image. Regenerate or revise the affected figure if any required check fails.

Use [the model-independent prompt template](../assets/framework-figure-prompt-template.md).
