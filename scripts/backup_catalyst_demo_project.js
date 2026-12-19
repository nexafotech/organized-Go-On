const fs = require('fs');
const path = require('path');

const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const IacAPI = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/endpoints/lib/iac').default;

async function run() {
  authNeeds();
  console.log('Auth initialized.');

  const projectId = '80167000000039001'; // Polls
  const iac = new IacAPI(projectId, { env: 'Development' });

  console.log(`Checking bundle status for project ${projectId}...`);
  const status = await iac.bundleStatus();
  console.log('Bundle status:', JSON.stringify(status, null, 2));

  console.log('Downloading export bundle zip...');
  const zipBuffer = await iac.bundleDownload();

  const backupDir = path.join(__dirname, '..', 'backups', 'catalyst_export');
  if (!fs.existsSync(backupDir)) {
    fs.mkdirSync(backupDir, { recursive: true });
  }

  const outZip = path.join(backupDir, 'Polls_demo_backup.zip');
  fs.writeFileSync(outZip, zipBuffer);
  console.log(`Successfully saved backup of Polls project to: ${outZip} (${zipBuffer.length} bytes)`);
}

run().catch((err) => {
  console.error('Backup error:', err);
  process.exit(1);
});
