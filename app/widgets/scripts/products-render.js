(() => {
  const COPY = {
    ru: {
      askAvailability: "Уточнить наличие",
      back: "Предыдущий",
      buy: "Купить",
      copied: "Скопировано!",
      darkTheme: "Темная тема",
      language: "Сменить язык",
      lightTheme: "Светлая тема",
      loading: "Загрузка",
      next: "Следующий",
      noManufacturer: "Производитель не указан",
      notFound: "Товар не найден",
      openProduct: "Открыть страницу товара",
      search: "Поиск",
      searchPlaceholder: "Искать по всем категориям",
      support: "Поддержка",
      supportClose: "Закрыть",
      supportTitle: "Уточнить наличие",
      unavailable: "Нет в наличии",
    },
    ro: {
      askAvailability: "Verifică disponibilitatea",
      back: "Înapoi",
      buy: "Cumpără",
      copied: "Copiat!",
      darkTheme: "Tema întunecată",
      language: "Schimbă limba",
      lightTheme: "Tema luminoasă",
      loading: "Se încarcă",
      next: "Următorul",
      noManufacturer: "Producătorul nu este indicat",
      notFound: "Produsul nu a fost găsit",
      openProduct: "Deschide pagina produsului",
      search: "Caută",
      searchPlaceholder: "Caută produse",
      support: "Suport",
      supportClose: "Închide",
      supportTitle: "Verifică disponibilitatea",
      unavailable: "Nu este în stoc",
    },
  };

  const SKELETON_CARD = `
    <article class="skeleton-card" aria-hidden="true">
      <div class="skeleton-block skeleton-image"></div>
      <div class="skeleton-block skeleton-title"></div>
      <div class="skeleton-block skeleton-title"></div>
      <div class="skeleton-block skeleton-meta"></div>
      <div class="skeleton-block skeleton-price"></div>
      <div class="skeleton-block skeleton-button"></div>
    </article>`;

  const attach = (ctx) => {
    const { state, dom, utils } = ctx;
    const {
      input,
      searchButton,
      track,
      leftArrow,
      rightArrow,
      languageButton,
      themeButton,
      supportButton,
      loadingOverlay,
    } = dom;
    const {
      normalizeText,
      escapeHtml,
      toMoney,
      computeDiscount,
      getFallbackImage,
      getActiveLanguage,
      setActiveLanguage,
      buildProductUrl,
      debugLog,
    } = utils;

    const getCopy = () => COPY[getActiveLanguage()] || COPY.ru;

    const getCurrentTheme = () =>
      ctx.theme?.getCurrentTheme?.() ||
      document.documentElement.getAttribute("data-theme") ||
      "light";

    const getLocalizedProductName = (product) => {
      const language = getActiveLanguage();
      const preferred = language === "ro" ? product.nameRo : product.nameRu;
      const fallback = language === "ro" ? product.nameRu : product.nameRo;
      return (
        normalizeText(preferred) ||
        normalizeText(fallback) ||
        normalizeText(product.name)
      );
    };

    const getLocalizedProductUrl = (product) => {
      const language = getActiveLanguage();
      const slug =
        normalizeText(
          language === "ro" ? product.productSlugRo : product.productSlugRu,
        ) || normalizeText(product.productSlug);
      return buildProductUrl(product.rawUrl, slug, language);
    };

    const setAttributes = (element, attributes) => {
      if (!(element instanceof HTMLElement)) {
        return;
      }
      for (const [name, value] of Object.entries(attributes)) {
        element.setAttribute(name, value);
      }
    };

    const renderStaticCopy = () => {
      const copy = getCopy();
      const language = getActiveLanguage();
      document.documentElement.lang = language;
      if (input instanceof HTMLInputElement) {
        input.placeholder = copy.searchPlaceholder;
        input.setAttribute("aria-label", copy.searchPlaceholder);
      }
      setAttributes(searchButton, { "aria-label": copy.search });
      setAttributes(leftArrow, { "aria-label": copy.back });
      setAttributes(rightArrow, { "aria-label": copy.next });
      setAttributes(supportButton, { "aria-label": copy.support });
      setAttributes(loadingOverlay?.firstElementChild, {
        "aria-label": copy.loading,
      });
      setAttributes(languageButton, {
        "aria-label": copy.language,
        title: copy.language,
      });
      if (languageButton instanceof HTMLElement) {
        languageButton.textContent = language === "ro" ? "RU" : "RO";
      }
      const currentTheme = getCurrentTheme();
      const themeLabel =
        currentTheme === "dark" ? copy.lightTheme : copy.darkTheme;
      setAttributes(themeButton, {
        "aria-label": themeLabel,
        title: themeLabel,
      });
      if (themeButton instanceof HTMLElement) {
        themeButton.dataset.themeState = currentTheme;
      }
      const supportTitle = document.getElementById("products-support-title");
      if (supportTitle instanceof HTMLElement) {
        supportTitle.textContent = copy.supportTitle;
      }
      setAttributes(document.getElementById("products-support-close"), {
        "aria-label": copy.supportClose,
      });
    };

    const updateCarouselControls = () => {
      if (!track || !leftArrow || !rightArrow) {
        return;
      }
      const canScroll = track.scrollWidth > track.clientWidth + 2;
      const maxScroll = Math.max(0, track.scrollWidth - track.clientWidth);
      leftArrow.disabled = !canScroll || track.scrollLeft <= 2;
      rightArrow.disabled = !canScroll || track.scrollLeft >= maxScroll - 2;
    };

    const renderProductCard = (product, copy) => {
      const hasBasePrice =
        typeof product.price === "number" && product.price > 0;
      const hasDiscountPrice =
        typeof product.discountPrice === "number" && product.discountPrice > 0;
      const hasDiscount =
        hasBasePrice &&
        hasDiscountPrice &&
        product.discountPrice < product.price;
      const effectivePrice = hasDiscount
        ? product.discountPrice
        : hasBasePrice
          ? product.price
          : null;
      const discount = hasDiscount
        ? computeDiscount(product.price, product.discountPrice)
        : null;
      const discountBadge = discount
        ? `<span class="discount">-${discount}%</span>`
        : "";
      const oldPriceLine = hasDiscount
        ? `<p class="old-price">${toMoney(product.price)} ${discountBadge}</p>`
        : "";
      const inStock = typeof effectivePrice === "number";
      const priceLine = inStock
        ? `<p class="new-price">${effectivePrice.toFixed(2)}<span class="new-price-currency"> MDL</span></p>`
        : `<p class="new-price is-unavailable">${escapeHtml(copy.unavailable)}</p>`;
      const safeName = escapeHtml(getLocalizedProductName(product));
      const safeProductUrl = escapeHtml(
        getLocalizedProductUrl(product) || "https://www.apteka.md/",
      );
      const safeProductId = escapeHtml(product.id);
      const actionButton = inStock
        ? `<a class="buy-link" href="${safeProductUrl}" target="_blank" rel="noopener noreferrer" aria-label="${escapeHtml(copy.openProduct)}: ${safeName}">${escapeHtml(copy.buy)}</a>`
        : `<button class="buy-link buy-link--ghost" type="button" data-action="support-contact" data-product-id="${safeProductId}">${escapeHtml(copy.askAvailability)}</button>`;

      return `
        <article class="product-card ${inStock ? "" : "is-unavailable"}" data-product-id="${safeProductId}">
          <img
            class="product-image"
            src="${escapeHtml(product.imageUrl)}"
            alt="${safeName}"
            loading="lazy"
            onerror="this.onerror=null;this.src='${escapeHtml(getFallbackImage())}'"
          />
          <h3 class="product-title">${safeName}</h3>
          <div class="product-manufacturer-row">
            <p class="manufacturer">${escapeHtml(product.manufacturer || copy.noManufacturer)}</p>
          </div>
          <div class="product-price-row">${oldPriceLine}</div>
          ${priceLine}
          ${actionButton}
        </article>
      `;
    };

    const renderProducts = () => {
      renderStaticCopy();
      if (!track) {
        return;
      }

      if (state.isLoading || !state.loadedOnce) {
        track.innerHTML = SKELETON_CARD.repeat(3);
        updateCarouselControls();
        return;
      }

      const copy = getCopy();
      if (!state.products.length) {
        track.innerHTML = `
          <article class="product-card product-card--empty" role="status" aria-live="polite">
            <div class="empty-state">
              <div class="empty-state-icon" aria-hidden="true">
                <svg viewBox="0 0 64 64" aria-hidden="true">
                  <path d="M20 16h18l10 10v22a4 4 0 0 1-4 4H20a4 4 0 0 1-4-4V20a4 4 0 0 1 4-4z"></path>
                  <path d="M38 16v10h10"></path>
                  <circle cx="28" cy="42" r="6.5"></circle>
                  <path d="M33 46l6 6"></path>
                  <path d="M24 28h12"></path>
                  <path d="M24 32h16"></path>
                </svg>
              </div>
              <h3 class="empty-state-title">${escapeHtml(copy.notFound)}</h3>
            </div>
          </article>
        `;
        track.classList.add("product-track--empty");
        updateCarouselControls();
        return;
      }

      track.classList.remove("product-track--empty");
      track.innerHTML = state.products
        .map((product) => renderProductCard(product, copy))
        .join("");

      for (const link of track.querySelectorAll("a.buy-link")) {
        link.addEventListener("click", (event) => {
          event.preventDefault();
          ctx.actions.openExternalLink?.(link.href);
          debugLog("buy_link_click", { url: link.href });
        });
      }

      updateCarouselControls();
    };

    const setLanguage = (language) => {
      const normalized = setActiveLanguage(language, { persist: true });
      if (!normalized) {
        return;
      }
      renderProducts();
      debugLog("language_applied", { language: normalized });
    };

    const toggleLanguage = () => {
      setLanguage(getActiveLanguage() === "ro" ? "ru" : "ro");
    };

    const setTheme = (theme) => {
      const normalized = normalizeText(theme).toLowerCase();
      if (normalized === "auto") {
        ctx.theme?.setAutoTheme?.();
      } else if (normalized === "dark" || normalized === "light") {
        ctx.theme?.setManualTheme?.(normalized);
      } else {
        return;
      }
      renderStaticCopy();
    };

    const toggleTheme = () => {
      setTheme(getCurrentTheme() === "dark" ? "light" : "dark");
    };

    ctx.copy = getCopy;
    ctx.ui.updateCarouselControls = updateCarouselControls;
    ctx.ui.renderProducts = renderProducts;
    ctx.ui.renderStaticCopy = renderStaticCopy;
    ctx.actions.setLanguage = setLanguage;
    ctx.actions.toggleLanguage = toggleLanguage;
    ctx.actions.setTheme = setTheme;
    ctx.actions.toggleTheme = toggleTheme;
  };

  window.ProductsRender = {
    attach,
  };
})();
