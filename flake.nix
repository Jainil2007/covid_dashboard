{
  description = "Production Multi-Model AI Development Workspace";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    systems.url = "github:nix-systems/default";
  };

  outputs = { self, nixpkgs, systems }:
    let
      forEachSystem = nixpkgs.lib.genAttrs (import systems);
    in
    {
      devShells = forEachSystem (system:
        let
          pkgs = import nixpkgs {
            inherit system;
            config.allowUnfree = true;
          };
        in
        {
          default = pkgs.mkShell {
            packages = with pkgs; [
              # 1. Python runtime with Multi-Provider AI SDKs
              (python3.withPackages (ps: with ps; [
                google-genai     # Google Gemini official SDK
                litellm          # Multi-provider universal router
                openai           # Standard OpenAI SDK (also used by Moonshot & Zhipu)
                requests         # Standard HTTP client
                httpx            # Async HTTP client
                pydantic         # Structured data validation
                python-dotenv    # Environment variable loader
                pandas
                streamlit
                plotly
              ]))

              # 2. Universal Terminal AI Pair Programmer
              aider-chat

              # 3. Code Intelligence & Formatters
              pyright
              ruff

              # 4. Build Utilities for Treesitter
              gcc
              gnumake
              unzip
            ];

            # Automated shell audit on folder entry
            shellHook = ''
              echo "=================================================="
              echo " Multi-Model AI Workspace Active"
              echo " Python: $(python3 --version)"
              echo "--------------------------------------------------"
              
              # Check which keys are currently populated in .env
              [ -n "$GEMINI_API_KEY" ]     && echo " [✓] Google Gemini key active"
              [ -n "$MOONSHOT_API_KEY" ]   && echo " [✓] Moonshot / Kimi key active"
              [ -n "$ZHIPUAI_API_KEY" ]    && echo " [✓] Zhipu AI (GLM-4) key active"
              [ -n "$OPENROUTER_API_KEY" ] && echo " [✓] OpenRouter key active"
              [ -n "$GROQ_API_KEY" ]       && echo " [✓] Groq key active"
              [ -n "$ANTHROPIC_API_KEY" ]  && echo " [✓] Anthropic key active"
              [ -n "$OPENAI_API_KEY" ]     && echo " [✓] OpenAI key active"
              
              echo "=================================================="
            '';
          };
        });
    };
}
