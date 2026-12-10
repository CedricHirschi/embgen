<h1 align=center><code>embgen</code></h1>

<div align="center">
  <image src="docs/banner_simple.svg" alt="embgen banner" width="400px"/>
</div>

[![Run Tests](https://github.com/CedricHirschi/embgen/actions/workflows/test.yml/badge.svg)](https://github.com/CedricHirschi/embgen/actions/workflows/test.yml)

---

> [!WARNING]
> This project is currently in an early development stage. While the core functionality is implemented and usable, expect breaking changes and incomplete features as we continue to develop and refine embgen.

## Overview

**embgen** is a unified code generator for embedded systems that generates code from YAML definitions.

### Example Use Cases

**Embedded Device Commands:** Imagine you have an embedded device that communicates with a host computer using a custom command protocol. You can define the commands in a YAML file and use embgen to generate C header files for the device firmware and Python code for the host application.

**Hardware Register Maps:** Define hardware register layouts in YAML and generate C headers for firmware, Python classes for testing, and Markdown documentation for reference.

**_Why should this be useful?_** One simple reason: **Single Source of Truth**. By defining your commands or registers in a single YAML file, you can automatically generate consistent code and documentation across multiple languages, formats and versions, reducing errors and saving development time.

```mermaid
flowchart TB
    subgraph DomainSub["Per Domain"]
        Domain["Domain<br>(Command Set)<br>(Register Map)"]
        Template["Template<br>_Jinja2_"]
    end
    subgraph ConfigSub["Per Run"]
        Config["Config<br>_YAML_"]
    end

    CodeGen["Code Generator"]
    Output["Generated Files<br>_Any Format_"]

    Domain --> |"Describe Data Structure"| CodeGen
    Template --> |"Describe Output Formatting"| CodeGen
    Config --> |"Describe Content"| CodeGen

    CodeGen --> |"Generates"| Output
```

### Design Philosophy

This package is designed with a modular architecture that allows easy extension through custom domains and templates.

You can think of a Domain as a plugin that knows how to interpret a specific type of YAML definition (e.g., command protocols, register maps) and generate code in various formats (C headers, Python, Markdown, etc.) using Jinja2 templates.

## Quick Start

### Installation

Run these commands from the repository root. uv installs embgen and its workspace plugins.

```bash
uv sync
uv run embgen list
```

### Generate Code

```bash
# Generate the demo's greeting file
uv run embgen generate demo plugins/embgen-demo/example/example.yml -o generated/

# Generate a register map with the example's output settings
uv run embgen generate registers plugins/embgen-registers/example/example.yml \
    plugins/embgen-registers/example/extensions.yml -o generated/
```

### Workspace Plugins

| Plugin | Description | Output formats |
| --- | --- | --- |
| `demo` | Greeting generator | Plain text |
| `registers` | Hardware register maps | Markdown, SystemRDL, Python |

## Documentation

You can view the full documentation on [github.io](https://cedrichirschi.github.io/embgen/). The documentation includes:

- [CLI Usage](docs/usage/cli.md): Complete command-line reference
- [Python API](docs/usage/python-api.md): Using embgen as a library
- [Built-in Domains](docs/domains/index.md): Commands, registers, JSON-RPC, NanoPB
- [Creating Domains](docs/extending/index.md): How to create custom domains
- [Architecture](docs/architecture/architecture.md): Internal design and module structure

## License

This project is licensed under the MIT License - see [LICENSE](LICENSE.md) for details.
