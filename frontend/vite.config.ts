import {defineConfig} from 'vite';import react from '@vitejs/plugin-react';
export default defineConfig({plugins:[react()],server:{port:5174,proxy:{'/video':'http://localhost:8001','/compose':'http://localhost:8001','/files':'http://localhost:8001','/health':'http://localhost:8001'}}});
