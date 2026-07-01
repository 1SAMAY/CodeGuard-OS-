const path = require("path");

exports.default = async function afterPack(context) {
  if (context.electronPlatformName !== "win32") {
    return;
  }

  const { rcedit } = await import("rcedit");
  const exePath = path.join(context.appOutDir, `${context.packager.appInfo.productFilename}.exe`);
  const iconPath = path.join(context.packager.projectDir, "assets", "icon.ico");

  await rcedit(exePath, {
    icon: iconPath,
    "file-version": context.packager.appInfo.version,
    "product-version": context.packager.appInfo.version,
    "version-string": {
      CompanyName: "CodeGuard OS",
      FileDescription: "CodeGuard OS",
      ProductName: "CodeGuard OS",
      OriginalFilename: "CodeGuard OS.exe"
    },
    "requested-execution-level": "asInvoker"
  });
};
