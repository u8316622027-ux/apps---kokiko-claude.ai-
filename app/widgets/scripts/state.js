(() => {
  const createContext = (root) => {
    const INITIAL_PAYLOAD_WAIT_MS = 10000;
    const INITIAL_PAYLOAD_POLL_MS = 140;
    const FALLBACK_IMAGE_PATH = "/assets/images/placeholder-600x600.png";
    const LANGUAGE_STORAGE_KEY = "apteka_widget_language";
    const SITE_BASE_URL = "https://www.apteka.md";

    const state = {
      loadedOnce: false,
      isSearching: false,
      isLoading: true,
      products: [],
      lastQuery: "",
      apiBaseUrl: "",
      requestedPage: "search",
      language: "",
      hostLocale: "",
    };

    const input = document.getElementById("products-search-input");
    const searchButton = document.getElementById("products-search-button");
    const logoLink = root.querySelector(".search-logo-link");
    const track = document.getElementById("product-track");
    const leftArrow = document.getElementById("products-arrow-left");
    const rightArrow = document.getElementById("products-arrow-right");
    const loadingOverlay = document.getElementById("products-loading-overlay");
    const supportButton = document.getElementById("products-support-button");
    const supportLayer = document.getElementById("products-support-layer");
    const supportPopup = document.getElementById("products-support-popup");
    const languageButton = document.getElementById("products-language-toggle");
    const themeButton = document.getElementById("products-theme-toggle");

    const normalizeText = (value) => String(value || "").trim();
    const normalizeLanguage = (value) => {
      const normalized = normalizeText(value).toLowerCase();
      if (normalized.startsWith("ro")) {
        return "ro";
      }
      if (normalized.startsWith("ru")) {
        return "ru";
      }
      return "";
    };
    const readStorageValue = (key) => {
      try {
        return window.localStorage.getItem(key);
      } catch (_error) {
        return null;
      }
    };
    const writeStorageValue = (key, value) => {
      try {
        window.localStorage.setItem(key, value);
      } catch (_error) {
        // Sandboxed iframes may block storage; the in-memory state still works.
      }
    };
    const setActiveLanguage = (language, options = {}) => {
      const normalized = normalizeLanguage(language);
      if (!normalized) {
        return "";
      }
      state.language = normalized;
      if (options.persist) {
        writeStorageValue(LANGUAGE_STORAGE_KEY, normalized);
      }
      return normalized;
    };
    setActiveLanguage(readStorageValue(LANGUAGE_STORAGE_KEY));

    const escapeHtml = (value) =>
      String(value || "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
    const debugLog = (eventName, payload) => {
      const name = normalizeText(eventName) || "event";
      const safePayload = payload && typeof payload === "object" ? payload : {};
      const record = {
        ts: new Date().toISOString(),
        event: name,
        payload: safePayload,
      };
      try {
        const prev = Array.isArray(window.__APTEKA_WIDGET_LOGS__)
          ? window.__APTEKA_WIDGET_LOGS__
          : [];
        window.__APTEKA_WIDGET_LOGS__ = prev.concat(record).slice(-250);
      } catch (_error) {
        // ignore logging storage errors
      }
      try {
        const level = normalizeText(
          String(safePayload.level || ""),
        ).toLowerCase();
        if (level === "error") {
          console.error("[products-widget]", name, safePayload);
          return;
        }
        if (level === "warn") {
          console.warn("[products-widget]", name, safePayload);
          return;
        }
        console.info("[products-widget]", name, safePayload);
      } catch (_error) {
        // ignore console errors
      }
    };

    const toMoney = (value) => {
      if (typeof value !== "number" || Number.isNaN(value)) {
        return "";
      }
      return `${value.toFixed(2)} MDL`;
    };

    const computeDiscount = (price, discountPrice) => {
      if (
        typeof price !== "number" ||
        typeof discountPrice !== "number" ||
        Number.isNaN(price) ||
        Number.isNaN(discountPrice) ||
        price <= 0 ||
        discountPrice >= price
      ) {
        return null;
      }
      return Math.max(1, Math.round(((price - discountPrice) / price) * 100));
    };

    const resolveImageUrl = (rawUrl) => {
      const imageUrl = normalizeText(rawUrl);
      if (!imageUrl) {
        return "";
      }
      if (imageUrl.startsWith("data:") || /^https?:\/\//i.test(imageUrl)) {
        return imageUrl;
      }
      const baseUrl = normalizeText(state.apiBaseUrl);
      if (!baseUrl) {
        return imageUrl;
      }
      try {
        return new URL(imageUrl, baseUrl).href;
      } catch (_error) {
        return imageUrl;
      }
    };

    const resolveUrl = (rawUrl, fallbackBase) => {
      const value = normalizeText(rawUrl);
      if (!value) {
        return "";
      }
      if (/^https?:\/\//i.test(value)) {
        return value;
      }
      try {
        return new URL(value, fallbackBase).href;
      } catch (_error) {
        return value;
      }
    };

    const getPreferredLanguage = () =>
      normalizeLanguage(state.hostLocale) ||
      normalizeLanguage(document.documentElement?.lang) ||
      normalizeLanguage(window.navigator?.language) ||
      "ru";
    const getActiveLanguage = (candidate) =>
      normalizeLanguage(candidate) ||
      normalizeLanguage(state.language) ||
      getPreferredLanguage();

    const getSiteBaseUrl = () => SITE_BASE_URL;

    const normalizeAptekaHost = (url) =>
      normalizeText(url)
        .replace(/^https?:\/\/api\.apteka\.md/i, SITE_BASE_URL)
        .replace(/^https?:\/\/stage\.apteka\.md/i, SITE_BASE_URL)
        .replace(/^http:\/\/www\.apteka\.md/i, SITE_BASE_URL);

    const buildProductUrl = (rawUrl, slug, language) => {
      const base = getSiteBaseUrl();
      const lang = language === "ro" ? "ro" : "ru";
      const normalizedSlug = normalizeText(slug);
      if (normalizedSlug) {
        return `${base}/${lang}/product/${encodeURIComponent(normalizedSlug)}`;
      }
      const resolved = normalizeAptekaHost(resolveUrl(rawUrl, base));
      if (resolved) {
        return resolved;
      }
      return `${base}/${lang}`;
    };

    const getFallbackImage = () => {
      const baseUrl = normalizeText(state.apiBaseUrl);
      if (!baseUrl) {
        return FALLBACK_IMAGE_PATH;
      }
      try {
        return new URL(FALLBACK_IMAGE_PATH, baseUrl).href;
      } catch (_error) {
        return FALLBACK_IMAGE_PATH;
      }
    };

    const setLoading = (nextValue) => {
      state.isLoading = Boolean(nextValue);
      if (state.isLoading) {
        root.classList.add("is-loading");
        return;
      }
      root.classList.remove("is-loading");
      if (loadingOverlay) {
        loadingOverlay.setAttribute("aria-hidden", "true");
      }
    };

    const extractItems = (payload) => {
      const candidates = [
        payload?.items,
        payload?.results,
        payload?.products,
        payload?.data?.items,
        payload?.data?.results,
        payload?.data?.products,
        payload,
      ];
      for (const candidate of candidates) {
        if (Array.isArray(candidate)) {
          return candidate.filter((item) => item && typeof item === "object");
        }
      }
      return [];
    };

    const pickImageFromObjects = (value) => {
      const fromObject = (row) =>
        resolveImageUrl(row.full) ||
        resolveImageUrl(row.preview) ||
        resolveImageUrl(row.url) ||
        resolveImageUrl(row.image) ||
        resolveImageUrl(row.src) ||
        resolveImageUrl(row.path);
      if (Array.isArray(value)) {
        for (const row of value) {
          if (typeof row === "string") {
            const fromString = resolveImageUrl(row);
            if (fromString) {
              return fromString;
            }
            continue;
          }
          if (row && typeof row === "object") {
            const found = fromObject(row);
            if (found) {
              return found;
            }
          }
        }
        return "";
      }
      if (value && typeof value === "object") {
        return fromObject(value);
      }
      return "";
    };

    const mapProduct = (item) => {
      const translations =
        typeof item.translations === "object" && item.translations
          ? item.translations
          : {};
      const meta = item.meta && typeof item.meta === "object" ? item.meta : {};
      const metaTranslations =
        typeof meta.translations === "object" && meta.translations
          ? meta.translations
          : {};
      const preferredLanguage = getActiveLanguage(item.language);

      const nameRu =
        normalizeText(item.name_ru) || normalizeText(translations.ru?.name);
      const nameRo =
        normalizeText(item.name_ro) || normalizeText(translations.ro?.name);
      const name =
        (preferredLanguage === "ro" ? nameRo || nameRu : nameRu || nameRo) ||
        normalizeText(item.name) ||
        "?????";
      const manufacturer = normalizeText(item.manufacturer);

      const price = Number(item.price ?? Number.NaN);
      const discountPrice = Number(
        item.discountPrice ?? item.discount_price ?? Number.NaN,
      );

      let imageUrl =
        resolveImageUrl(item.image) ||
        resolveImageUrl(item.image_url) ||
        resolveImageUrl(item.imageUrl) ||
        resolveImageUrl(item.picture) ||
        resolveImageUrl(item.photo) ||
        resolveImageUrl(item.thumbnail);
      if (!imageUrl) {
        imageUrl =
          resolveImageUrl(meta.image) ||
          resolveImageUrl(meta.image_url) ||
          resolveImageUrl(meta.thumbnail) ||
          pickImageFromObjects(meta.images) ||
          pickImageFromObjects(item.images) ||
          pickImageFromObjects(item.gallery) ||
          pickImageFromObjects(item.photos) ||
          pickImageFromObjects(item.media);
      }
      if (!imageUrl) {
        imageUrl = getFallbackImage();
      }

      const productId =
        normalizeText(item.id) ||
        normalizeText(item.product_id) ||
        normalizeText(item.productId) ||
        normalizeText(item.item_id) ||
        normalizeText(item.sku);
      const rawUrl =
        normalizeText(item.product_url) ||
        normalizeText(item.productUrl) ||
        normalizeText(item.url) ||
        normalizeText(item.link) ||
        normalizeText(item.permalink);
      const slugRu =
        normalizeText(item.slug_ru) ||
        normalizeText(metaTranslations.ru?.slug) ||
        normalizeText(translations.ru?.slug);
      const slugRo =
        normalizeText(item.slug_ro) ||
        normalizeText(metaTranslations.ro?.slug) ||
        normalizeText(translations.ro?.slug);
      const slug =
        (preferredLanguage === "ro" ? slugRo || slugRu : slugRu || slugRo) ||
        normalizeText(item.slug);
      if (!slug && !rawUrl) {
        debugLog("product_link_missing", { productId, preferredLanguage });
      }

      return {
        id: productId,
        name,
        nameRu,
        nameRo,
        manufacturer,
        price: Number.isNaN(price) ? null : price,
        discountPrice: Number.isNaN(discountPrice) ? null : discountPrice,
        imageUrl,
        productSlug: slug,
        productSlugRu: slugRu,
        productSlugRo: slugRo,
        rawUrl,
        productUrl: buildProductUrl(rawUrl, slug, preferredLanguage),
      };
    };

    return {
      root,
      state,
      constants: {
        INITIAL_PAYLOAD_WAIT_MS,
        INITIAL_PAYLOAD_POLL_MS,
        LANGUAGE_STORAGE_KEY,
      },
      dom: {
        input,
        searchButton,
        logoLink,
        track,
        leftArrow,
        rightArrow,
        loadingOverlay,
        supportButton,
        supportLayer,
        supportPopup,
        languageButton,
        themeButton,
      },
      ui: {
        renderProducts: () => {},
        renderStaticCopy: () => {},
        updateCarouselControls: () => {},
        toggleSupportPopup: (_nextState) => {},
      },
      actions: {
        searchProducts: (_query) => Promise.resolve(),
        setLanguage: (_language) => {},
        toggleLanguage: () => {},
        setTheme: (_theme) => {},
        toggleTheme: () => {},
        openSupportPopup: () => {},
        openExternalLink: (_url) => {},
      },
      tools: {
        waitForInitialPayload: () => Promise.resolve(false),
      },
      utils: {
        normalizeText,
        normalizeLanguage,
        setActiveLanguage,
        escapeHtml,
        debugLog,
        toMoney,
        computeDiscount,
        resolveImageUrl,
        resolveUrl,
        getPreferredLanguage,
        getActiveLanguage,
        buildProductUrl,
        getFallbackImage,
        setLoading,
        extractItems,
        mapProduct,
      },
    };
  };

  window.ProductsState = {
    createContext,
  };
})();
