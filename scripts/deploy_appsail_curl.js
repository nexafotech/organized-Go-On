const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const cred = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default;

async function deployDirect() {
  authNeeds();
  const token = await cred.getAccessToken();

  const bundlePath = path.join(__dirname, '..', 'backups', 'deploy_bundle.zip');
  if (!fs.existsSync(bundlePath)) {
    throw new Error('deploy_bundle.zip does not exist!');
  }
  const fileSize = fs.statSync(bundlePath).size;
  console.log(`Bundle ready: ${bundlePath} (${(fileSize / (1024 * 1024)).toFixed(2)} MB)`);

  const configPath = path.join(__dirname, '..', 'backups', 'configuration.json');
  const configuration = {
    startup_command: 'python3 main.py',
    port: 9000,
    environment: {
      variables: {
        ENVIRONMENT: 'production',
        PORT: '9000'
      }
    }
  };
  fs.writeFileSync(configPath, JSON.stringify(configuration), 'utf-8');

  const projectId = '80167000000041010';
  const orgId = '60091639007';

  const args = [
    '--ssl-no-revoke',
    '-v',
    '-X', 'PUT',
    '-H', `Authorization: Bearer ${token}`,
    '-H', 'Accept: application/vnd.catalyst.v2+json',
    '-H', 'X-CATALYST-Environment: Development',
    '-H', `CATALYST-ORG: ${orgId}`,
    '-F', 'name=go-on-backend',
    '-F', 'stack=python_3_11',
    '-F', 'memory=512',
    '-F', `configuration=<${configPath}`,
    '-F', `code=@${bundlePath};type=application/zip`,
    `https://api.catalyst.zoho.in/baas/v1/project/${projectId}/appsail/upsert`
  ];

  console.log('Launching curl with clean argument vector...');
  const startTime = Date.now();

  const child = spawn('curl.exe', args, { stdio: ['ignore', 'pipe', 'pipe'] });

  let stdout = '';
  let stderr = '';

  child.stdout.on('data', (d) => {
    stdout += d.toString();
  });

  child.stderr.on('data', (d) => {
    const text = d.toString();
    stderr += text;
    const lines = text.split('\n');
    for (const l of lines) {
      if (
        l.includes('< HTTP/') ||
        l.includes('We are completely uploaded') ||
        l.includes('upload completely sent off') ||
        l.includes('* Connected') ||
        l.includes('SSL connection')
      ) {
        console.log(`[CURL] ${l.trim()}`);
      }
    }
  });

  child.on('close', (code) => {
    const duration = ((Date.now() - startTime) / 1000).toFixed(1);
    console.log(`\nCurl finished with code ${code} in ${duration}s!`);
    console.log('--- STDOUT ---');
    console.log(stdout);
    if (code !== 0) {
      console.log('--- STDERR ---');
      console.log(stderr);
    }
  });
}

deployDirect().catch((e) => {
  console.error(e);
  process.exit(1);
});
