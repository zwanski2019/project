# Deployment Guide

## Local Development

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/zwanski-live.git
   cd zwanski-live
   ```

2. Create and activate a virtual environment:
   ```bash
   # Windows
   python -m venv venv
   .\venv\Scripts\activate
   
   # Mac/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up your TMDB API key:
   ```bash
   # Copy the template file
   cp .streamlit/secrets.toml.template .streamlit/secrets.toml
   # Then edit .streamlit/secrets.toml and add your TMDB API key
   ```

5. Run the app locally:
   ```bash
   streamlit run app.py
   ```

## Cloudflare Workers Deployment

### Prerequisites
- Cloudflare account
- Wrangler CLI installed (`npm install -g wrangler`)
- Node.js and npm installed

### Steps

1. Install the required Node.js dependencies:
   ```bash
   npm init -y
   npm install @cloudflare/workers-types @types/node typescript wrangler --save-dev
   ```

2. Create a new Cloudflare Worker project:
   ```bash
   npx wrangler init zwanski-live-worker
   cd zwanski-live-worker
   ```

3. Replace the contents of `src/index.ts` with:
   ```typescript
   import { handleRequest } from './handler'
   
   addEventListener('fetch', (event) => {
     event.respondWith(handleRequest(event.request))
   })
   ```

4. Create `src/handler.ts`:
   ```typescript
   export async function handleRequest(request: Request): Promise<Response> {
     // Your worker logic here
     return new Response('Hello from Zwanski Live Worker!', {
       headers: { 'content-type': 'text/plain' },
     })
   }
   ```

5. Update `wrangler.toml`:
   ```toml
   name = "zwanski-live"
   type = "webpack"
   account_id = "your_account_id"
   workers_dev = true
   route = ""
   zone_id = ""
   
   [site]
   bucket = "../public"
   entry-point = "./workers-site"
   ```

6. Deploy to Cloudflare Workers:
   ```bash
   npx wrangler login
   npx wrangler publish
   ```

## Environment Variables

Set your environment variables in the Cloudflare Workers dashboard:
- `TMDB_API_KEY`: Your TMDB API key
- `NODE_ENV`: Set to 'production' in production

## Custom Domain (Optional)

1. Go to your Cloudflare dashboard
2. Select your domain
3. Go to the 'Workers' tab
4. Add a route that points to your worker

## Monitoring

- Use Cloudflare's built-in analytics
- Set up error tracking with Sentry or similar service
- Monitor API usage to stay within TMDB's rate limits
