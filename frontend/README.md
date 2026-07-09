# Frontend

React + Vite + TypeScript frontend for the Solitar voice assistant POC.

## Stack

- React 19, Vite, TypeScript
- oxlint for linting, vitest + Testing Library for tests
- Prettier for formatting

## Commands

```bash
npm install      # install deps
npm run dev      # start dev server (http://localhost:5173)
npm run lint     # lint
npm run build    # type-check + build
npm test         # run tests once
npm run test:watch  # run tests in watch mode
```

## Dev proxy

`/api` requests are proxied to `http://localhost:8000` (the FastAPI backend) during development. No CORS configuration needed.
