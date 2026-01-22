STEP 1: Log in to Admin Panel -> F12 -> Application -> Copy 'token'.

STEP 2: Run the script directly:
        .\hydrate_assets.ps1 -ApiUrl <API_URL>

STEP 3: Paste your token when prompted (It will be hidden).

Optional:
- To avoid passing the API URL every time, set an environment variable in the same PowerShell session:
  $env:HYDRATE_API_URL = "<API_URL>"
  .\hydrate_assets.ps1

- If images are hosted on a different domain than the API, pass that base:
  .\hydrate_assets.ps1 -ApiUrl <API_URL> -ImageBaseUrl <IMAGE_BASE_URL>
