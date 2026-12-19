import { expect, test, type Page } from "@playwright/test";

const PASSWORD = process.env.ITO_SEED_PASSWORD ?? "";

async function login(page: Page, email: string) {
  await page.goto("/login");
  await page.getByLabel("Correo").fill(email);
  await page.getByLabel("Contraseña").fill(PASSWORD);
  await page.getByRole("button", { name: "Ingresar" }).click();
}

test.beforeAll(() => {
  expect(PASSWORD.length, "Defina ITO_SEED_PASSWORD").toBeGreaterThanOrEqual(12);
});

test("jefatura inicia sesión, ve su dashboard y crea un proyecto auditado", async ({ page }) => {
  await login(page, "jefa@andes.demo");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  await expect(page.getByText("Módulo no disponible aún").first()).toBeVisible();

  await page.getByRole("link", { name: "Proyectos" }).click();
  await page.getByRole("button", { name: "Nuevo proyecto" }).click();
  const code = `E2E-${Date.now()}`;
  await page.getByLabel("Código").fill(code);
  await page.getByLabel("Nombre").fill("Proyecto creado por E2E");
  await page.getByRole("button", { name: "Crear", exact: true }).click();
  await expect(page.getByRole("cell", { name: code })).toBeVisible();

  await page.getByRole("link", { name: "Auditoría" }).click();
  await expect(page.getByRole("cell", { name: "project.created" }).first()).toBeVisible();
});

test("usuario no puede acceder a proyectos de otra organización", async ({ page }) => {
  await login(page, "jefa@andes.demo");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  const me = await (await page.request.get("/api/v1/auth/me")).json();
  expect(me.memberships).toHaveLength(1);

  const platform = await page.request.get("/api/v1/platform/organizations");
  expect(platform.status()).toBe(403);
  // El id de la otra organización se obtiene como superadmin en un contexto separado.
  const other = await page.context().browser()!.newContext({ baseURL: page.url() });
  const rootPage = await other.newPage();
  await login(rootPage, "root@ito.demo");
  await rootPage.waitForURL(/\/app$/);
  const orgs = await (await rootPage.request.get("/api/v1/platform/organizations")).json();
  const pacifico = orgs.find((o: { slug: string }) => o.slug === "inspecciones-pacifico-demo");
  await other.close();

  const res = await page.request.get(`/api/v1/orgs/${pacifico.id}/projects`);
  expect(res.status()).toBe(404);
  await page.goto(`/o/${pacifico.id}/projects`);
  await expect(page.getByText("Organización no encontrada o sin acceso.")).toBeVisible();
});

test("usuario no autorizado no accede a la consola SaaS", async ({ page }) => {
  await login(page, "admin@andes.demo");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  await page.goto("/platform");
  await expect(page.getByText("Acceso restringido a administradores de la plataforma.")).toBeVisible();
});

test("ITO solo ve el proyecto asignado y no puede crear", async ({ page }) => {
  await login(page, "ito@andes.demo");
  await page.getByRole("link", { name: "Proyectos" }).click();
  await expect(page.getByRole("cell", { name: "AND-001" })).toBeVisible();
  await expect(page.getByRole("cell", { name: "AND-002" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Nuevo proyecto" })).toHaveCount(0);
});

test("ITO carga un documento al proyecto asignado y el duplicado se rechaza", async ({ page }) => {
  await login(page, "ito@andes.demo");
  await page.getByRole("link", { name: "Proyectos" }).click();
  await page.getByRole("row", { name: /AND-001/ }).getByRole("link").click();
  await expect(page.getByRole("heading", { name: "Documentos" })).toBeVisible();

  const name = `Acta E2E ${Date.now()}.pdf`;
  const file = { name, mimeType: "application/pdf", buffer: Buffer.from(`%PDF-1.7\n${name}\n%%EOF\n`) };
  await page.getByLabel("Cargar documento").setInputFiles(file);
  await expect(page.getByText(`«${name}» cargado.`)).toBeVisible();
  await expect(page.getByRole("link", { name })).toBeVisible();

  await page.getByLabel("Cargar documento").setInputFiles({ ...file, name: "copia.pdf" });
  await expect(page.getByText("Este archivo ya fue cargado en el proyecto (mismo contenido)")).toBeVisible();

  await page.getByLabel("Cargar documento").setInputFiles({
    name: "falso.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("esto no es un PDF"),
  });
  await expect(page.getByText("El contenido del archivo no corresponde a un .pdf válido")).toBeVisible();
});
