# Konvert 101: Complete Setup & Self-Hosting Guide 🚀

Konvert does not upload your documents to centralized cloud servers. Instead, **you** host the conversion backend yourself. 

By following this guide, you will set up a local Docker backend on your computer that your mobile app will securely communicate with. Your documents never leave your control, and everything is instantly deleted from the server after conversion.

---

## 🛠️ Prerequisites

Before starting, verify you have the following installed on your host machine:
1. **Docker Desktop** ([Download here](https://www.docker.com/products/docker-desktop/)) - Required to run the containerized backend.
2. **Active Internet Connection** - Required to route traffic from your mobile device to your home server.

---

## 🌐 Step 1: Claim Your Free Static Domain (Ngrok)

To allow the Konvert mobile app to reach your home machine securely over cellular data or external Wi-Fi, you need a public URL. We use **Ngrok** to create a secure, encrypted HTTPS tunnel.

1. Sign up for a free [ngrok account](https://dashboard.ngrok.com/).
2. Go to your Ngrok Dashboard and retrieve your **Auth Token**.
3. Go to the **Domains** section and claim your **Free Static Domain** (e.g., `fancy-otter-123.ngrok-free.app`). This domain is permanent and free!

---

## 🐳 Step 2: Deployment Methods

Choose **one** of the two methods below to spin up your backend:

### Method A: Docker Compose (Recommended & Easiest)
This method spins up both the backend API and the Ngrok tunnel inside Docker automatically. You do not need to install Ngrok on your local machine.

1. **Download the Backend Files**:
   Download the **`backend.zip`** from the [Konvert Releases Page](https://github.com/TUSHAR91316/Konvert-Website/releases/latest) (or navigate to the `/backend` folder if you cloned the source code).
2. **Extract & Open**:
   Extract the zip file and open a Terminal / Command Prompt inside that directory.
3. **Configure Environment variables**:
   Locate `.env.example` in the folder, rename it to `.env`, and open it in a text editor. Add your credentials:
   ```env
   NGROK_AUTHTOKEN=your_actual_ngrok_auth_token_here
   NGROK_DOMAIN=fancy-otter-123.ngrok-free.app
   KONVERT_API_KEY=a_long_random_password
   ```
   **Do not skip `KONVERT_API_KEY`.** Your tunnel address is public; without a key, anyone who finds it can use your server. Any long random text works.
4. **Launch the Stack**:
   Run the following command:
   ```bash
   docker-compose up -d --build
   ```
   *Your server and secure tunnel are now running in the background!*

---

### Method B: Standalone Docker (Manual / Developer Mode)
Choose this if you want to run the Docker container manually and tunnel the traffic yourself using a local Ngrok or Cloudflare installation.

1. **Build & Run the Container**:
   Open terminal in the `/backend` folder and run:
   ```bash
   # Build the image
   docker build -t konvert-backend .

   # Run the container (maps backend port 8080 to host port 8080)
   docker run -d -p 8080:8080 -e KONVERT_API_KEY=a_long_random_password --name konvert-backend konvert-backend
   ```
2. **Expose the Port**:
   In a separate terminal window, use your preferred tunneling tool:
   * **Using Ngrok CLI**:
     ```bash
     ngrok http 8080 --url=fancy-otter-123.ngrok-free.app
     ```
   * **Using Cloudflare Tunnel (Alternative)**:
     ```bash
     cloudflared tunnel --url http://localhost:8080
     ```

---

## 📱 Step 3: Configure the Mobile App

Point the Konvert app to your running backend:

1. **Get the App**: Download and install the latest APK from the GitHub releases page.
2. **Go to Settings**: Open Konvert, go to **Settings** (or tap the System Status card on the Dashboard).
3. **Enter Backend URL**: 
   * Paste your static domain URL (including `https://`). Example: `https://fancy-otter-123.ngrok-free.app`
   * Enter the same **API key** you set as `KONVERT_API_KEY`.
   * Tap **Test Connection** or save.
4. **Convert Safely!**
   When converting Word, Excel, or PPT documents, they travel over your tunnel, convert locally on your own computer, and are wiped immediately afterward.

---

## 🔍 Step 4: Verify Your Server Status & Telemetry

You can verify if your server and telemetry system are running properly using `curl` in your terminal:
```bash
curl -H "ngrok-skip-browser-warning: true" -H "X-Konvert-Key: a_long_random_password" https://fancy-otter-123.ngrok-free.app/health/details
```

It should return a live JSON response:
```json
{
  "status": "ok",
  "cpu_percent": 2.4,
  "memory_used_mb": 450,
  "memory_total_mb": 16384,
  "disk_free_gb": 120
}
```

---

## 🛠️ Troubleshooting & FAQs

### Port 8080 is already in use (`Bind for 0.0.0.0:8080 failed`)
If you previously ran a standalone Docker container (`konvert-backend`), it will hold port 8080 and prevent `docker-compose` from binding:
```bash
# Stop and remove the standalone container
docker stop konvert-backend
docker rm konvert-backend

# Start the Docker Compose stack (API + Ngrok)
docker-compose up -d --build
```
Alternatively, open `docker-compose.yml` and change the host port mapping (`9090:8080`).

### Docker Desktop Windows Networking (`host.docker.internal`)
Inside Docker Desktop on Windows, the Ngrok container forwards traffic to the API container via `host.docker.internal:8080`. The included `docker-compose.yml` pre-configures `extra_hosts: ["host.docker.internal:host-gateway"]` so DNS lookup succeeds inside the container.

### Ngrok Browser Warning Page
When accessing the tunnel via a browser, Ngrok displays a free-tier warning page. The Konvert mobile client automatically passes the header `ngrok-skip-browser-warning: true` on every HTTP request to bypass this warning and communicate with the API directly.

### Checking Server Logs
If document conversions are failing, inspect the logs to diagnose the issue:
* **Docker Compose**: `docker-compose logs -f`
* **Standalone Docker**: `docker logs -f konvert-backend`
