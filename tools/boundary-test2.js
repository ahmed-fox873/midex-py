(async () => {
  const out = {};
  const ask = document.querySelector("#ask");
  ask.value = "مساجد المعادي";
  ask.dispatchEvent(new Event("input", { bubbles: true }));
  document.querySelector("#go").click();
  await new Promise((r) => { const t = setInterval(() => { if (MX.state && MX.state.result) { clearInterval(t); r(); } }, 500); setTimeout(() => { clearInterval(t); r(); }, 60000); });
  const b64 = "UEsDBBQAAAAIAIabl119Gp7pSAAAAOwAAAAKAAAAbWFhZGkyLnNocGNgUOdiwA7KXjAzMLACGfKtrwN32Nk7BO2Qa3390dbBGASC7R1OL3Td9vmvrQMO/ciAEYgdiDELpJAVqgmXWlx6YerR+TD1AFBLAwQUAAAACACGm5ddUP+nwDYAAABsAAAACgAAAG1hYWRpMi5zaHhjYFDnYsAOzF4wMzCwAhnyra8Dd9jZOwTtkGt9/dHWwRgEgu0dTi903fb5r60DDv3IwAiIHQBQSwMEFAAAAAgAhpuXXalrFrReAAAAswAAAAoAAABtYWFkaTIuZGJmY67jEWdkYGBIZAhkwAb8HH1doUxnEKGBRT7eMQinPK+Cb2JiSqZCaXFqkUJSfmleSmJRpQI2cGPtjfU3O26sV7ix/GbLzdYbO28sBwp0KdxsvdkGIlpuNgJ5CgpSAFBLAwQUAAAACACGm5ddhxtQyXcAAACNAAAACgAAAG1hYWRpMi5wcmpzd/V3dw6OVgIS8eHuwfGGlhYmSjoujiGhvtFKLkhCwQEerkH+ni7RSggxM2NzC0Njcx0jSws9I1NzIyNjUzPj2FidgCBPX1egfvei1NS88szkDCUdg1idUD/PEKCZqelAUaCAnoGhuYmpsZGlkamhpaWJMVAjAFBLAQIUAxQAAAAIAIabl119Gp7pSAAAAOwAAAAKAAAAAAAAAAAAAACkgQAAAABtYWFkaTIuc2hwUEsBAhQDFAAAAAgAhpuXXVD/p8A2AAAAbAAAAAoAAAAAAAAAAAAAAKSBcAAAAG1hYWRpMi5zaHhQSwECFAMUAAAACACGm5ddqWsWtF4AAACzAAAACgAAAAAAAAAAAAAApIHOAAAAbWFhZGkyLmRiZlBLAQIUAxQAAAAIAIabl12HG1DJdwAAAI0AAAAKAAAAAAAAAAAAAACkgVQBAABtYWFkaTIucHJqUEsFBgAAAAAEAAQA4AAAAPMBAAAAAA==";
  const bin = atob(b64);
  const u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  const fz = new File([u8], "maadi2.zip", { type: "application/zip" });
  const inp = document.querySelector("#file");
  const dt = new DataTransfer(); dt.items.add(fz); inp.files = dt.files;
  inp.dispatchEvent(new Event("change", { bubbles: true }));
  await new Promise((r) => setTimeout(r, 3000));
  out.zip = (document.querySelector("#uploadInfo") || {}).innerText || "";
  const kml = "<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>maadi.kml</name>\n<Placemark><name>حدود المعادي (KML)</name><Polygon><outerBoundaryIs><LinearRing>\n<coordinates>31.245,29.945,12 31.325,29.945,10 31.325,29.992,8 31.245,29.992,9 31.245,29.945,12</coordinates>\n</LinearRing></outerBoundaryIs></Polygon></Placemark></Document></kml>";
  const fk = new File([kml], "maadi.kml", { type: "application/vnd.google-earth.kml+xml" });
  const dt2 = new DataTransfer(); dt2.items.add(fk); inp.files = dt2.files;
  inp.dispatchEvent(new Event("change", { bubbles: true }));
  await new Promise((r) => setTimeout(r, 2000));
  out.kml = (document.querySelector("#uploadInfo") || {}).innerText || "";
  return JSON.stringify(out);
})()
