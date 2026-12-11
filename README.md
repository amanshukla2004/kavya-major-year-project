# GRDH-ED // Pipeline Visualizer

*General Reversible Data Hiding in the Encrypted Domain with Multiple Data Hiders Based on Secret Sharing and Hamming Code*

## Overview
This project implements a cryptographic research framework that allows highly sensitive images (like medical X-rays) to be stored securely on cloud servers while seamlessly embedding secret textual data (like patient diagnostics) directly inside the encrypted image.

Traditionally, modifying an encrypted image ruins it, or makes it impossible to recover the secret text if even one server goes offline. **This project solves this through Distributed Trust and Homomorphic Secret Sharing.**

## Core Technologies
1. **Shamir's Secret Sharing ($k$-out-of-$n$):** We mathematically split data into $n$ pieces. Only $k$ pieces are needed to rebuild it. This guarantees fault tolerance—if several servers crash or get hacked, the data is not lost.
2. **(7,4) Hamming Code:** An Error Correction Code that allows us to intentionally introduce a tiny, mathematically calculated error (the secret text) into the image data. When fixing the error during reconstruction, the 'fix' restores the image perfectly, and the 'error location' extracts the secret text!

## Architecture & Data Flow

```mermaid
graph TD
    subgraph Owners
    img[Cover Image] --> prep[Hamming Preprocessing]
    prep --> shareImg[Image Secret Sharing]
    shareImg --> c1[CShare 1]
    shareImg --> c2[CShare 2]

    sec[Secret Data] --> shareSec[Data Secret Sharing]
    shareSec --> d1[DShare 1]
    shareSec --> d2[DShare 2]
    end

    subgraph Servers
    c1 --> h1((Server 1))
    d1 --> h1
    h1 -- XOR Addition --> m1[Marked Share 1]

    c2 --> h2((Server 2))
    d2 --> h2
    h2 -- XOR Addition --> m2[Marked Share 2]
    end

    subgraph Receiver
    m1 --> collect[Download k Shares]
    m2 --> collect
    
    collect --> recon[Polynomial Math]
    recon --> sep{Hamming Code Check}
    
    sep -- Fix Error --> outImg[Original Image]
    sep -- Find Error --> outSec[Original Text]
    end
```

### Step-by-Step Walkthrough
* **Step 1 (The Owners):** The original image is converted using Hamming codes and split into Image Shares (`CShares`). Meanwhile, the secret text data is split into Data Shares (`DShares`).
* **Step 2 (The Cloud Servers):** One `CShare` and one `DShare` are sent to each cloud server. The server acts blindly—it takes the two encrypted pieces and adds them together using Galois Field (XOR) math to create a `Marked Share` ($MShare$). It then deletes the original pieces.
* **Step 3 (The Receiver):** When authorized personnel need the data, they download at least $k$ `Marked Shares`. They use Lagrange Polynomial Interpolation to combine them mathematically.
* **Step 4 (The Magic Split):** Because of how the data was added, the combined result triggers a 1-bit Hamming error. By locating the error, the secret text is extracted. By correcting the error, the original image is perfectly restored!

## Advantages of this Framework
1. **Zero Distortion:** Both the image and the secret data are recovered 100% losslessly.
2. **Double Fault Tolerance:** Even if some cloud servers are destroyed or hacked, BOTH the image and the text survive as long as we have $k$ shares.
3. **High Capacity:** Because we don't have to reserve empty space in the image before encrypting, we can cram a lot more secret data inside it compared to older methods.

---

## Running the Application

### Local Development

#### Backend (Python/FastAPI)
```bash
pip install -r backend/requirements.txt
python backend/api.py
```

#### Frontend (React/Vite)
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173/`. Vite automatically proxies `/api/*` requests to `http://localhost:8000`.

### Single-Service Deployment (GitHub -> Render / Railway / Docker)

You do **not** need to deploy the frontend and backend separately. `backend/api.py` serves both the `/api/*` endpoints and the built `frontend/dist` static site from a single server.

- **Option A — Docker (recommended):**
  ```bash
  docker build -t grdh-ed .
  docker run -p 8000:8000 grdh-ed
  ```
- **Option B — Render / Railway / PaaS:**
  - **Build Command:** `pip install -r backend/requirements.txt && cd frontend && npm ci && npm run build`
  - **Start Command:** `python backend/api.py` (reads `PORT` from environment automatically, defaulting to `8000`)
