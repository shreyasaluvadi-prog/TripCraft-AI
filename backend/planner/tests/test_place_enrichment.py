
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import SimpleTestCase

from planner.services.place_enrichment import (
    clean_attribution,
    get_wikidata_entity,
    get_wikidata_description,
    get_image_details,
    search_wikimedia_image,
)


class PlaceEnrichmentTests(SimpleTestCase):

    def setUp(self):
        cache.clear()

    # -----------------------------------------
    # ATTRIBUTION CLEANING TESTS
    # -----------------------------------------

    def test_cleans_html_attribution(self):
        result = clean_attribution("<span>John Doe</span>")
        self.assertEqual(result, "John Doe")

    def test_cleans_html_entities(self):
        result = clean_attribution("John &amp; Jane")
        self.assertEqual(result, "John & Jane")

    def test_returns_empty_string_for_empty_attribution(self):
        self.assertEqual(clean_attribution(""), "")
        self.assertEqual(clean_attribution(None), "")

    # -----------------------------------------
    # WIKIDATA ENTITY TESTS
    # -----------------------------------------

    def test_rejects_invalid_wikidata_id(self):
        with patch(
            "planner.services.place_enrichment.requests.get"
        ) as mock_get:
            result = get_wikidata_entity("invalid")

            self.assertIsNone(result)
            mock_get.assert_not_called()

    def test_returns_none_for_missing_wikidata_id(self):
        with patch(
            "planner.services.place_enrichment.requests.get"
        ) as mock_get:
            result = get_wikidata_entity(None)

            self.assertIsNone(result)
            mock_get.assert_not_called()

    @patch("planner.services.place_enrichment.requests.get")
    def test_retrieves_wikidata_entity(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "entities": {
                "Q15189": {
                    "id": "Q15189",
                    "descriptions": {
                        "en": {
                            "value": "Historic monument in Hyderabad"
                        }
                    },
                    "claims": {},
                }
            }
        }
        mock_get.return_value = mock_response

        result = get_wikidata_entity("Q15189")

        self.assertEqual(result["id"], "Q15189")
        mock_response.raise_for_status.assert_called_once()

        self.assertEqual(
            mock_get.call_args.kwargs["params"]["ids"],
            "Q15189",
        )

    # -----------------------------------------
    # WIKIDATA DESCRIPTION TESTS
    # -----------------------------------------

    def test_extracts_wikidata_description(self):
        entity = {
            "descriptions": {
                "en": {
                    "value": "Historic monument in Hyderabad"
                }
            }
        }

        result = get_wikidata_description(entity)

        self.assertEqual(
            result,
            "Historic monument in Hyderabad",
        )

    def test_returns_none_when_description_is_missing(self):
        entity = {"descriptions": {}}

        result = get_wikidata_description(entity)

        self.assertIsNone(result)

    def test_returns_none_for_missing_entity(self):
        self.assertIsNone(get_wikidata_description(None))

    def test_strips_description_whitespace(self):
        entity = {
            "descriptions": {
                "en": {
                    "value": "  Historic monument  "
                }
            }
        }

        result = get_wikidata_description(entity)

        self.assertEqual(result, "Historic monument")

    # -----------------------------------------
    # ENRICHMENT CACHE TESTS
    # -----------------------------------------

    def test_caches_successful_enrichment_result(self):
        from planner.services.place_enrichment import enrich_place

        place = {
            "name": "Charminar",
            "city": "Hyderabad",
        }

        enriched_place = {
            **place,
            "image_url": "https://example.com/charminar.jpg",
            "description": "A historic monument in Hyderabad.",
        }

        with patch(
            "planner.services.place_enrichment._build_enriched_place",
            return_value=enriched_place,
        ) as mock_build:

            first_result = enrich_place(place)
            second_result = enrich_place(place)

        self.assertEqual(first_result, enriched_place)
        self.assertEqual(second_result, enriched_place)

        # The second call should use the cached result.
        mock_build.assert_called_once_with(place)

    def test_caches_incomplete_enrichment_result(self):
        from planner.services.place_enrichment import enrich_place

        place = {
            "name": "Unknown Place",
            "city": "Hyderabad",
        }

        incomplete_result = {
            **place,
            "image_url": None,
            "description": None,
            "image_attribution": None,
            "description_source": None,
        }

        with patch(
            "planner.services.place_enrichment._build_enriched_place",
            return_value=incomplete_result,
        ) as mock_build:

            first_result = enrich_place(place)
            second_result = enrich_place(place)

        self.assertEqual(first_result, incomplete_result)
        self.assertEqual(second_result, incomplete_result)

        mock_build.assert_called_once_with(place)

    # -----------------------------------------
    # WIKIMEDIA IMAGE DETAILS TESTS
    # -----------------------------------------

    @patch("planner.services.place_enrichment.requests.get")
    def test_retrieves_wikimedia_image_details(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "query": {
                "pages": {
                    "123": {
                        "imageinfo": [{
                            "url": "https://commons.wikimedia.org/example.jpg",
                            "extmetadata": {
                                "Artist": {"value": "John Doe"},
                                "LicenseShortName": {
                                    "value": "CC BY-SA 4.0"
                                },
                                "LicenseUrl": {
                                    "value": (
                                        "https://creativecommons.org/"
                                        "licenses/by-sa/4.0/"
                                    )
                                },
                            },
                        }]
                    }
                }
            }
        }
        mock_get.return_value = mock_response

        from planner.services.place_enrichment import get_image_details

        image_url, attribution = get_image_details("Charminar.jpg")

        self.assertEqual(
            image_url,
            "https://commons.wikimedia.org/example.jpg",
        )
        self.assertEqual(attribution["artist"], "John Doe")
        self.assertEqual(attribution["license"], "CC BY-SA 4.0")
        self.assertEqual(
            attribution["license_url"],
            "https://creativecommons.org/licenses/by-sa/4.0/",
        )

    def test_returns_none_for_missing_image_name(self):
        from planner.services.place_enrichment import get_image_details

        image_url, attribution = get_image_details("")

        self.assertIsNone(image_url)
        self.assertIsNone(attribution)

    @patch("planner.services.place_enrichment.requests.get")
    def test_handles_malformed_wikimedia_query_response(
        self,
        mock_get,
    ):
        malformed_responses = [
            {"query": None},
            {"query": []},
            {"query": {}},
            {"query": {"pages": None}},
            {"query": {"pages": []}},
        ]

        for response_data in malformed_responses:
            with self.subTest(response=response_data):
                mock_response = Mock()
                mock_response.json.return_value = response_data
                mock_get.return_value = mock_response

                image_url, attribution = get_image_details(
                    "Charminar.jpg"
                )

                self.assertIsNone(image_url)
                self.assertIsNone(attribution)

    # -----------------------------------------
    # WIKIDATA IMAGE CLAIM TESTS
    # -----------------------------------------

    @patch("planner.services.place_enrichment.get_image_details")
    def test_retrieves_image_from_wikidata_claim(self, mock_details):
        from planner.services.place_enrichment import get_wikimedia_image

        mock_details.return_value = (
            "https://example.com/charminar.jpg",
            {"artist": "John Doe"},
        )

        entity = {
            "claims": {
                "P18": [{
                    "mainsnak": {
                        "datavalue": {
                            "value": "Charminar.jpg"
                        }
                    }
                }]
            }
        }

        image_url, attribution = get_wikimedia_image(entity)

        self.assertEqual(
            image_url,
            "https://example.com/charminar.jpg",
        )
        self.assertEqual(attribution["artist"], "John Doe")
        mock_details.assert_called_once_with("Charminar.jpg")

    def test_returns_none_when_wikidata_has_no_image(self):
        from planner.services.place_enrichment import get_wikimedia_image

        image_url, attribution = get_wikimedia_image({
            "claims": {}
        })

        self.assertIsNone(image_url)
        self.assertIsNone(attribution)

    # -----------------------------------------
    # WIKIMEDIA COMMONS SEARCH TESTS
    # -----------------------------------------

    def test_skips_commons_search_without_place_name(self):
        from planner.services.place_enrichment import search_wikimedia_image

        image_url, attribution = search_wikimedia_image({
            "name": "",
            "city": "Hyderabad",
        })

        self.assertIsNone(image_url)
        self.assertIsNone(attribution)

    @patch("planner.services.place_enrichment.requests.get")
    def test_finds_matching_commons_image(self, mock_get):
        from planner.services.place_enrichment import search_wikimedia_image

        mock_response = Mock()
        mock_response.json.return_value = {
            "query": {
                "pages": {
                    "123": {
                        "title": "File:Charminar Hyderabad.jpg",
                        "imageinfo": [{
                            "url": "https://commons.wikimedia.org/charminar.jpg",
                            "extmetadata": {
                                "Categories": {
                                    "value": "Charminar Hyderabad monuments"
                                },
                                "ImageDescription": {
                                    "value": "Charminar monument in Hyderabad"
                                },
                                "Artist": {"value": "Photographer"},
                                "LicenseShortName": {
                                    "value": "CC BY-SA"
                                },
                                "LicenseUrl": {
                                    "value": (
                                        "https://creativecommons.org/"
                                        "licenses/by-sa/4.0/"
                                    )
                                },
                            },
                        }],
                    }
                }
            }
        }
        mock_get.return_value = mock_response

        image_url, attribution = search_wikimedia_image({
            "name": "Charminar",
            "city": "Hyderabad",
        })

        self.assertEqual(
            image_url,
            "https://commons.wikimedia.org/charminar.jpg",
        )
        self.assertEqual(attribution["artist"], "Photographer")
        self.assertEqual(attribution["license"], "CC BY-SA")

    @patch("planner.services.place_enrichment.requests.get")
    def test_skips_malformed_wikimedia_search_responses(
        self,
        mock_get,
    ):
        malformed_responses = [
            {"query": None},
            {"query": []},
            {"query": {}},
            {"query": {"pages": None}},
            {"query": {"pages": []}},
        ]

        for response_data in malformed_responses:
            with self.subTest(response=response_data):
                mock_response = Mock()
                mock_response.json.return_value = response_data
                mock_get.return_value = mock_response

                image_url, attribution = search_wikimedia_image({
                    "name": "Charminar",
                    "city": "Hyderabad",
                })

                self.assertIsNone(image_url)
                self.assertIsNone(attribution)

    # -----------------------------------------
    # WIKIPEDIA DESCRIPTION TESTS
    # -----------------------------------------

    def test_rejects_invalid_wikipedia_tag(self):
        from planner.services.place_enrichment import get_wikipedia_description

        self.assertIsNone(get_wikipedia_description(None))
        self.assertIsNone(get_wikipedia_description("Charminar"))
        self.assertIsNone(get_wikipedia_description(":Charminar"))
        self.assertIsNone(get_wikipedia_description("en:"))

    @patch("planner.services.place_enrichment.requests.get")
    def test_retrieves_wikipedia_description(self, mock_get):
        from planner.services.place_enrichment import get_wikipedia_description

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "extract": "Charminar is a historic monument in Hyderabad."
        }
        mock_get.return_value = mock_response

        result = get_wikipedia_description("en:Charminar")

        self.assertEqual(
            result,
            "Charminar is a historic monument in Hyderabad.",
        )

    @patch("planner.services.place_enrichment.requests.get")
    def test_returns_none_for_wikipedia_404(self, mock_get):
        from planner.services.place_enrichment import get_wikipedia_description

        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        result = get_wikipedia_description("en:UnknownPlace")

        self.assertIsNone(result)

    @patch("planner.services.place_enrichment.requests.get")
    def test_ignores_wikipedia_disambiguation_page(self, mock_get):
        from planner.services.place_enrichment import get_wikipedia_description

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "type": "disambiguation",
            "extract": "This page refers to multiple topics.",
        }
        mock_get.return_value = mock_response

        result = get_wikipedia_description("en:Example")

        self.assertIsNone(result)

    # -----------------------------------------
    # COMPLETE PLACE ENRICHMENT TESTS
    # -----------------------------------------

    @patch("planner.services.place_enrichment.get_wikidata_entity")
    @patch("planner.services.place_enrichment.get_wikimedia_image")
    @patch("planner.services.place_enrichment.get_wikipedia_description")
    def test_enriches_place_with_wikidata_image_and_wikipedia_description(
        self,
        mock_wikipedia,
        mock_wikimedia,
        mock_wikidata,
    ):
        from planner.services.place_enrichment import enrich_place

        mock_wikidata.return_value = {"id": "Q15189"}
        mock_wikimedia.return_value = (
            "https://example.com/charminar.jpg",
            {"artist": "Photographer", "license": "CC BY-SA"},
        )
        mock_wikipedia.return_value = (
            "Charminar is a historic monument in Hyderabad."
        )

        place = {
            "name": "Charminar",
            "city": "Hyderabad",
            "wikidata": "Q15189",
            "wikipedia": "en:Charminar",
        }

        result = enrich_place(place)

        self.assertEqual(
            result["image_url"],
            "https://example.com/charminar.jpg",
        )
        self.assertEqual(
            result["description"],
            "Charminar is a historic monument in Hyderabad.",
        )
        self.assertEqual(
            result["image_attribution"]["artist"],
            "Photographer",
        )
        self.assertEqual(
            result["description_source"],
            "https://en.wikipedia.org/wiki/Charminar",
        )
        
        self.assertEqual(
            result["description_source"],
            "https://en.wikipedia.org/wiki/Charminar",
        )

        mock_wikidata.assert_called_once_with("Q15189")
        mock_wikimedia.assert_called_once_with({"id": "Q15189"})
        mock_wikipedia.assert_called_once_with("en:Charminar")

    @patch("planner.services.place_enrichment.get_wikidata_entity")
    @patch("planner.services.place_enrichment.get_wikimedia_image")
    @patch("planner.services.place_enrichment.search_wikimedia_image")
    @patch("planner.services.place_enrichment.get_wikipedia_description")
    def test_uses_commons_image_as_fallback(
        self,
        mock_wikipedia,
        mock_commons,
        mock_wikimedia,
        mock_wikidata,
    ):
        from planner.services.place_enrichment import enrich_place

        mock_wikidata.return_value = {"id": "Q15189"}
        mock_wikimedia.return_value = (None, None)
        mock_commons.return_value = (
            "https://example.com/commons-image.jpg",
            {"artist": "Commons Photographer"},
        )
        mock_wikipedia.return_value = None

        result = enrich_place({
            "name": "Charminar",
            "city": "Hyderabad",
            "wikidata": "Q15189",
            "wikipedia": "en:Charminar",
        })

        self.assertEqual(
            result["image_url"],
            "https://example.com/commons-image.jpg",
        )
        self.assertEqual(
            result["image_attribution"]["artist"],
            "Commons Photographer",
        )
        mock_commons.assert_called_once()

    @patch("planner.services.place_enrichment.get_wikidata_entity")
    @patch("planner.services.place_enrichment.get_wikidata_description")
    @patch("planner.services.place_enrichment.get_wikipedia_description")
    def test_uses_wikidata_description_as_fallback(
        self,
        mock_wikipedia,
        mock_description,
        mock_wikidata,
    ):
        from planner.services.place_enrichment import enrich_place

        mock_wikidata.return_value = {"id": "Q15189"}
        mock_wikipedia.return_value = None
        mock_description.return_value = (
            "A historic monument in Hyderabad."
        )

        result = enrich_place({
            "name": "Charminar",
            "city": "Hyderabad",
            "wikidata": "Q15189",
            "wikipedia": "en:Charminar",
        })

        self.assertEqual(
            result["description"],
            "A historic monument in Hyderabad.",
        )
        self.assertEqual(
            result["description_source"],
            "https://www.wikidata.org/wiki/Q15189",
        )

    @patch("planner.services.place_enrichment.search_wikimedia_image")
    def test_returns_none_for_unavailable_enrichment_data(
        self,
        mock_commons,
    ):
        from planner.services.place_enrichment import enrich_place

        mock_commons.return_value = (None, None)

        result = enrich_place({
            "name": "Unknown Place",
            "city": "Hyderabad",
        })

        self.assertIsNone(result["image_url"])
        self.assertIsNone(result["description"])
        self.assertIsNone(result["image_attribution"])
        self.assertIsNone(result["description_source"])

        self.assertEqual(result["name"], "Unknown Place")
        self.assertEqual(result["city"], "Hyderabad")

        mock_commons.assert_called_once()

    @patch("planner.services.place_enrichment.get_wikidata_entity")
    @patch("planner.services.place_enrichment.search_wikimedia_image")
    @patch("planner.services.place_enrichment.get_wikipedia_description")
    def test_handles_wikidata_and_enrichment_request_failures(
        self,
        mock_wikipedia,
        mock_commons,
        mock_wikidata,
    ):
        import requests

        from planner.services.place_enrichment import enrich_place

        mock_wikidata.side_effect = requests.ConnectionError(
            "Wikidata unavailable"
        )
        mock_commons.side_effect = requests.ConnectionError(
            "Commons unavailable"
        )
        mock_wikipedia.side_effect = requests.ConnectionError(
            "Wikipedia unavailable"
        )

        result = enrich_place({
            "name": "Charminar",
            "city": "Hyderabad",
            "wikidata": "Q15189",
            "wikipedia": "en:Charminar",
        })

        self.assertIsNone(result["image_url"])
        self.assertIsNone(result["description"])
        self.assertIsNone(result["image_attribution"])
        self.assertIsNone(result["description_source"])
