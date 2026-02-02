import { defineConfig } from 'vite';
import { resolve } from 'path';

export default defineConfig({
    build: {
        rollupOptions: {
            input: {
                main: resolve(__dirname, 'index.html'),
                blog: resolve(__dirname, 'blog.html'),
                properties: resolve(__dirname, 'properties.html'),
                contact: resolve(__dirname, 'contact.html'),
                privacy: resolve(__dirname, 'privacy-policy.html'),
                terms: resolve(__dirname, 'terms-and-conditions.html'),
                '404': resolve(__dirname, '404.html'),
                // Add nested pages if Vite doesn't pick them up automatically, 
                // but for dev mode resolve() is mainly for build.
            },
        },
    },
});
