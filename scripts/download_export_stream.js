const https = require('https');
const fs = require('fs');
const path = require('path');

const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const cred = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default;

async function downloadExport(projectId, outFilename) {
  authNeeds();
  const token = await cred.getAccessToken();

  const outPath = path.join(__dirname, '..', 'backups', 'catalyst_export', outFilename);
  const fileStream = fs.createWriteStream(outPath);

  const options = {
    hostname: 'api.catalyst.zoho.in',
    port: 443,
    path: `/baas/v1/project/${projectId}/export/download`,
    method: 'GET',
    headers: {
      'Authorization': 'Bearer ' + token,
      'Accept': 'application/vnd.catalyst.v2+json',
      'X-CATALYST-Environment': 'Development',
      'CATALYST-ORG': '60091639007'
    }
  };

  return new Promise((resolve, reject) => {
    console.log(`Requesting export download for project ${projectId}...`);
    const req = https.request(options, (res) => {
      console.log(`HTTP ${res.statusCode}: ${res.headers['content-type']}`);
      if (res.statusCode !== 200) {
        let errBody = '';
        res.on('data', d => errBody += d);
        res.on('end', () => reject(new Error(`Server returned ${res.statusCode}: ${errBody}`)));
        return;
      }

      let totalBytes = 0;
      res.on('data', (chunk) => {
        totalBytes += chunk.length;
      });

      res.pipe(fileStream);

      fileStream.on('finish', () => {
        fileStream.close();
        console.log(`Saved ${outPath} (${totalBytes} bytes).`);
        resolve(outPath);
      });
    });

    req.on('error', (e) => reject(e));
    req.end();
  });
}

downloadExport('80167000000039001', 'Polls_demo_backup.zip')
  .then(() => process.exit(0))
  .catch((e) => {
    console.error('Error downloading:', e);
    process.exit(1);
  });
