const fs = require('fs');
const path = require('path');

const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const AppSail = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/endpoints/lib/appsail').default;
const API = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/internal/api').default;

async function deployAppSail() {
  authNeeds();

  const bundlePath = path.join(__dirname, '..', 'backups', 'deploy_bundle.zip');
  if (!fs.existsSync(bundlePath)) {
    throw new Error('deploy_bundle.zip does not exist!');
  }
  const fileSize = fs.statSync(bundlePath).size;
  console.log(`Bundle ready: ${bundlePath} (${(fileSize / (1024 * 1024)).toFixed(2)} MB)`);

  const projectId = '80167000000041010';
  const orgId = '60091639007';

  const opts = {
    headers: { 'CATALYST-ORG': orgId },
    env: 'Development',
    origin: 'https://api.catalyst.zoho.in'
  };

  const appSail = new AppSail(projectId, opts);

  console.log('1. Requesting signed S3/Stratus upload URL for go-on-backend...');
  const sigData = await appSail.getSignedUrl('go-on-backend');
  console.log(`Signed URL acquired. Object key: ${sigData.object_key}`);

  console.log('2. Streaming bundle to Zoho Stratus storage bucket...');
  const startTime = Date.now();
  const fileStream = fs.createReadStream(bundlePath);

  await appSail.uploadToBucket({
    signedUrl: sigData.signed_url,
    length: fileSize,
    stream: fileStream,
    name: 'go-on-backend'
  });
  const uploadDuration = ((Date.now() - startTime) / 1000).toFixed(1);
  console.log(`Upload to Stratus completed in ${uploadDuration}s!`);

  console.log('3. Triggering AppSail upsert deployment with uploaded object key...');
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

  const deployStartTime = Date.now();
  const api = new API(opts);
  const upsertRes = await api.put(`/baas/v1/project/${projectId}/appsail/upsert`, {
    formData: {
      name: 'go-on-backend',
      stack: 'python_3_11',
      memory: 512,
      configuration: JSON.stringify(configuration),
      local_object_key: sigData.object_key
    }
  });

  const deployDuration = ((Date.now() - deployStartTime) / 1000).toFixed(1);
  console.log(`\nAppSail deployment finalized in ${deployDuration}s!`);
  console.log('Deployment Result:', JSON.stringify(upsertRes.body, null, 2));
}

deployAppSail().catch(err => {
  console.error('Deployment failed:', err);
  process.exit(1);
});
