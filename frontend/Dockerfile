FROM node:20-alpine

# Prit një argument ndërtimi me këtë emër
ARG VITE_API_BASE_URL

# Krijo një variabël ambienti brenda imazhit me vlerën e argumentit
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

WORKDIR /app

# Kjo është komanda e saktë, pa variablin e shtuar
COPY package*.json ./

RUN npm install

COPY . .

# Sigurohu që komanda jote përmban --host
# Disa versione të npm kërkojnë "--" për të kaluar argumenta te skripti
CMD ["npm", "run", "dev", "--", "--host"]