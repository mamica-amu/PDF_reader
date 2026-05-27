const form = document.querySelector("#uploadForm");
const statusBox = document.querySelector("#status");
const summary = document.querySelector("#summary");
const tabs = document.querySelector("#tabs");
const panels = document.querySelector("#panels");
const fileInput = document.querySelector("#pdfFile");
const urlInput = document.querySelector("#pdfUrl");
const dropZone = document.querySelector("#dropZone");
const fileMeta = document.querySelector("#fileMeta");
const localPreviewPanel = document.querySelector("#localPreviewPanel");
const localPdfFrame = document.querySelector("#localPdfFrame");
const selectedFileName = document.querySelector("#selectedFileName");
const clearFile = document.querySelector("#clearFile");

let currentManifest = null;
let localPreviewUrl = null;

function outputUrl(path) {
  return `/outputs/${currentManifest.id}/${path}`;
}

function setStatus(message, isError = false) {
  statusBox.textContent = message;
  statusBox.classList.toggle("error", isError);
}

function clearNode(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function formatBytes(bytes) {
  if (!bytes) {
    return "0 B";
  }
  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / 1024 ** index).toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

function revokeLocalPreview() {
  if (localPreviewUrl) {
    URL.revokeObjectURL(localPreviewUrl);
    localPreviewUrl = null;
  }
}

function setSelectedFile(file) {
  revokeLocalPreview();

  if (!file) {
    fileMeta.textContent = "Brak wybranego pliku.";
    selectedFileName.textContent = "PDF";
    localPdfFrame.removeAttribute("src");
    localPreviewPanel.classList.add("hidden");
    return;
  }

  if (file.type && file.type !== "application/pdf") {
    setStatus("Wybierz plik w formacie PDF.", true);
    fileInput.value = "";
    setSelectedFile(null);
    return;
  }

  urlInput.value = "";
  localPreviewUrl = URL.createObjectURL(file);
  localPdfFrame.src = localPreviewUrl;
  selectedFileName.textContent = file.name;
  fileMeta.textContent = `${file.name} · ${formatBytes(file.size)}`;
  localPreviewPanel.classList.remove("hidden");
  setStatus("Plik wybrany. Możesz sprawdzić podgląd i rozpocząć przetwarzanie.");
}

function createLink(label, path) {
  const row = document.createElement("div");
  row.className = "file-row";

  const link = document.createElement("a");
  link.className = "link-button";
  link.href = outputUrl(path);
  link.target = "_blank";
  link.rel = "noreferrer";
  link.textContent = label;

  const meta = document.createElement("small");
  meta.textContent = path;

  row.append(link, meta);
  return row;
}

async function renderText() {
  const container = document.querySelector("#textPages");
  clearNode(container);
  const response = await fetch(outputUrl(currentManifest.files.text));
  const data = await response.json();

  for (const page of data.pages) {
    const section = document.createElement("article");
    section.className = "text-page";

    const heading = document.createElement("h2");
    heading.textContent = `Strona ${page.page}`;

    const text = document.createElement("pre");
    text.textContent = page.text || "Brak warstwy tekstowej na tej stronie.";

    section.append(heading, text);
    container.append(section);
  }
}

function renderPreview() {
  const container = document.querySelector("#previewPages");
  clearNode(container);

  for (const file of currentManifest.files.previews) {
    const img = document.createElement("img");
    img.src = outputUrl(file);
    img.alt = file;
    container.append(img);
  }
}

function renderImages() {
  const container = document.querySelector("#imageGrid");
  clearNode(container);

  if (!currentManifest.files.images.length) {
    container.textContent = "Nie znaleziono obrazów osadzonych w PDF.";
    return;
  }

  for (const image of currentManifest.files.images) {
    const tile = document.createElement("article");
    tile.className = "image-tile";

    const img = document.createElement("img");
    img.src = outputUrl(image.file);
    img.alt = `Obraz ze strony ${image.page}`;

    const meta = document.createElement("small");
    meta.textContent = `Strona ${image.page}, ${image.width || "?"} x ${image.height || "?"}, xref ${image.xref}`;

    const link = document.createElement("a");
    link.href = outputUrl(image.file);
    link.target = "_blank";
    link.rel = "noreferrer";
    link.textContent = "Otwórz obraz";

    tile.append(img, meta, link);
    container.append(tile);
  }
}

function renderLinks() {
  const variants = document.querySelector("#variantLinks");
  const files = document.querySelector("#fileLinks");
  clearNode(variants);
  clearNode(files);

  variants.append(
    createLink("PDF bez tekstu", currentManifest.files.variants.without_text),
    createLink("PDF bez obrazów", currentManifest.files.variants.without_images),
    createLink("PDF bez tekstu i obrazów", currentManifest.files.variants.without_text_and_images),
  );

  files.append(
    createLink("Oryginalny PDF", currentManifest.files.original_pdf),
    createLink("Tekst JSON", currentManifest.files.text),
    createLink("HTML", currentManifest.files.html),
    createLink("Nagłówek TXT", currentManifest.files.header),
    createLink("Manifest JSON", "manifest.json"),
  );
}

function renderMetadata() {
  const container = document.querySelector("#metadataGrid");
  clearNode(container);

  const rows = [
    ["Nazwa pliku", currentManifest.original_name],
    ["Rozmiar źródła", formatBytes(currentManifest.diagnostics.source_size_bytes)],
    ["Czas przetwarzania", `${currentManifest.diagnostics.processing_seconds} s`],
    ["Szyfrowany", currentManifest.diagnostics.is_encrypted ? "Tak" : "Nie"],
    ["Strony", currentManifest.page_count],
    ["Obrazy", currentManifest.image_count],
    ["Bloki tekstu", currentManifest.text_blocks],
  ];

  for (const [label, value] of Object.entries(currentManifest.metadata || {})) {
    rows.push([label, value]);
  }

  for (const [label, value] of rows) {
    const row = document.createElement("div");
    row.className = "metadata-row";

    const key = document.createElement("span");
    key.textContent = label;

    const val = document.createElement("strong");
    val.textContent = value || "Brak";

    row.append(key, val);
    container.append(row);
  }
}

async function renderManifest(manifest) {
  currentManifest = manifest;
  document.querySelector("#pageCount").textContent = manifest.page_count;
  document.querySelector("#textBlocks").textContent = manifest.text_blocks;
  document.querySelector("#imageCount").textContent = manifest.image_count;
  document.querySelector("#headerText").textContent = manifest.header || "Nie rozpoznano nagłówka.";
  document.querySelector("#htmlFrame").src = outputUrl(manifest.files.html);

  summary.classList.remove("hidden");
  tabs.classList.remove("hidden");
  panels.classList.remove("hidden");

  renderPreview();
  await renderText();
  renderImages();
  renderMetadata();
  renderLinks();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setStatus("Przetwarzanie PDF...");

  const formData = new FormData(form);
  try {
    const response = await fetch("/api/process", {
      method: "POST",
      body: formData,
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Nie udało się przetworzyć PDF.");
    }
    await renderManifest(data);
    setStatus(`Gotowe: ${data.original_name}`);
  } catch (error) {
    setStatus(error.message, true);
  }
});

fileInput.addEventListener("change", () => {
  setSelectedFile(fileInput.files[0]);
});

urlInput.addEventListener("input", () => {
  if (urlInput.value.trim()) {
    fileInput.value = "";
    setSelectedFile(null);
  }
});

clearFile.addEventListener("click", () => {
  fileInput.value = "";
  setSelectedFile(null);
  setStatus("Wczytaj plik PDF albo podaj adres URL.");
});

for (const eventName of ["dragenter", "dragover"]) {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add("drag-over");
  });
}

for (const eventName of ["dragleave", "drop"]) {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove("drag-over");
  });
}

dropZone.addEventListener("drop", (event) => {
  const file = event.dataTransfer.files[0];
  if (!file) {
    return;
  }

  const dataTransfer = new DataTransfer();
  dataTransfer.items.add(file);
  fileInput.files = dataTransfer.files;
  setSelectedFile(file);
});

tabs.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-tab]");
  if (!button) {
    return;
  }

  for (const tab of tabs.querySelectorAll("button")) {
    tab.classList.toggle("active", tab === button);
  }

  for (const panel of panels.querySelectorAll(".panel")) {
    panel.classList.toggle("active", panel.id === button.dataset.tab);
  }
});
