import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

def index(request):
    """Landing page with quick assessment link"""
    return render(request, 'core/index.html')

@csrf_exempt
def quick_assessment(request):
    """One-page dynamic assessment tool"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            direction = data.get('direction')
            
            if direction == 'arriving':
                return handle_arriving_assessment(data)
            elif direction == 'leaving':
                return handle_leaving_assessment(data)
            elif direction == 'treaty':
                return handle_treaty_assessment(data)
            else:
                return JsonResponse({'error': 'Ugyldig retning'}, status=400)
                
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Ugyldig JSON'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return render(request, 'core/quick_assessment.html')

def handle_arriving_assessment(data):
    """Handle arriving Norway assessment with exact same logic as arriving app"""
    
    # Extract form data
    income_year = data.get('income_year')
    departure_country = data.get('departure_country')
    arrival_date = data.get('arrival_date')  # Optional since we simplified
    departure_date_from_origin = data.get('departure_date_from_origin')  # Optional since we simplified
    
    # Basic validation - only require income_year and departure_country
    if not all([income_year, departure_country]):
        return JsonResponse({
            'status': 'incomplete',
            'next_question': 'basic_info',
            'message': 'Vennligst oppgi inntektsår og avreiseland'
        })
    
    # Parse dates for calculations (optional since we simplified)
    arrival_dt = None
    departure_dt = None
    if arrival_date:
        try:
            from datetime import datetime
            arrival_dt = datetime.strptime(arrival_date, '%Y-%m-%d')
        except:
            return JsonResponse({'error': 'Invalid arrival date format'}, status=400)
    
    if departure_date_from_origin:
        try:
            from datetime import datetime
            departure_dt = datetime.strptime(departure_date_from_origin, '%Y-%m-%d')
        except:
            return JsonResponse({'error': 'Invalid departure date format'}, status=400)
    
    # EXACT SAME LOGIC AS ARRIVING APP - Day counting rules
    days_in_norway_12_months = data.get('days_in_norway_12_months')
    days_in_norway_36_months = data.get('days_in_norway_36_months')
    
    if days_in_norway_12_months is None:
        # Need to ask about 12-month period
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'days_12_months',
            'question_text': 'Hvor mange dager vil du oppholde deg i Norge i 12-månedersperioden fra ankomst?',
            'question_type': 'number',
            'field_name': 'days_in_norway_12_months'
        })
    
    # Check 183-day rule
    if int(days_in_norway_12_months) >= 183:
        # Norwegian resident - check if also resident in departure country
        resident_departure_country = data.get('resident_departure_country')
        if resident_departure_country is None:
            return JsonResponse({
                'status': 'needs_info',
                'next_question': 'departure_residency',
                'question_text': f'Vil du forbli skattepliktig i {departure_country} mens du er i Norge?',
                'question_type': 'boolean',
                'field_name': 'resident_departure_country'
            })
        
        if resident_departure_country:
            # Double residency - recommend treaty
            return JsonResponse({
                'status': 'complete',
                'outcome': 'double_tax_treaty',
                'title': '⚖️ Dobbel Skatteplikt Oppdaget',
                'details': f'Du vil være norsk skattepliktig (183+ dager) OG forbli skattepliktig i {departure_country}.',
                'recommendation': 'treaty_assessment',
                'treaty_countries': ['Norway', departure_country]
            })
        else:
            # Single Norwegian residency
            return JsonResponse({
                'status': 'complete',
                'outcome': 'norwegian_residency_only',
                'title': '🇳🇴 Kun Norsk Skatteplikt',
                'details': f'Du vil bli norsk skattepliktig ({days_in_norway_12_months} dager ≥ 183) og vil ikke forbli skattepliktig i {departure_country}.'
            })
    
    # Check 36-month rule if 12-month rule not met
    if days_in_norway_36_months is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'days_36_months',
            'question_text': 'Hvor mange dager vil du oppholde deg i Norge i 36-månedersperioden fra ankomst?',
            'question_type': 'number',
            'field_name': 'days_in_norway_36_months'
        })
    
    if int(days_in_norway_36_months) >= 270:
        # Same logic as 183-day rule
        resident_departure_country = data.get('resident_departure_country')
        if resident_departure_country is None:
            return JsonResponse({
                'status': 'needs_info',
                'next_question': 'departure_residency',
                'question_text': f'Vil du forbli skattepliktig i {departure_country} mens du er i Norge?',
                'question_type': 'boolean',
                'field_name': 'resident_departure_country'
            })
        
        if resident_departure_country:
            return JsonResponse({
                'status': 'complete',
                'outcome': 'double_tax_treaty',
                'title': '⚖️ Dobbel Skatteplikt Oppdaget',
                'details': f'Du vil være norsk skattepliktig (270+ dager i 36 måneder) OG forbli skattepliktig i {departure_country}.',
                'recommendation': 'treaty_assessment',
                'treaty_countries': ['Norway', departure_country]
            })
        else:
            return JsonResponse({
                'status': 'complete',
                'outcome': 'norwegian_residency_only',
                'title': '🇳🇴 Kun Norsk Skatteplikt',
                'details': f'Du vil bli norsk skattepliktig ({days_in_norway_36_months} dager ≥ 270 i 36 måneder) og vil ikke forbli skattepliktig i {departure_country}.'
            })
    else:
        # Limited tax liability only
        return JsonResponse({
            'status': 'complete',
            'outcome': 'limited_tax_liability',
            'title': '🏠 Kun Begrenset Skatteplikt',
            'details': f'Du vil ikke bli norsk skattepliktig ({days_in_norway_12_months} dager < 183, {days_in_norway_36_months} dager < 270).'
        })

def handle_leaving_assessment(data):
    """Handle leaving Norway assessment with exact same logic as leaving app"""
    
    # Extract basic info
    income_year = data.get('income_year')
    departure_date = data.get('departure_date')  # Optional since we simplified
    destination_country = data.get('destination_country')
    
    # Basic validation - only require income_year and destination_country
    if not all([income_year, destination_country]):
        return JsonResponse({
            'status': 'incomplete',
            'next_question': 'basic_info',
            'message': 'Vennligst oppgi inntektsår og destinasjonsland'
        })
    
    # EXACT SAME LOGIC AS LEAVING APP
    # Step 1: Permanent or temporary move?
    stay_permanent = data.get('stay_permanent')
    if stay_permanent is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'stay_permanent',
            'question_text': 'Er flyttingen din til utlandet permanent?',
            'question_type': 'boolean',
            'field_name': 'stay_permanent'
        })
    
    # FIX: Convert string to boolean if needed
    if isinstance(stay_permanent, str):
        stay_permanent = stay_permanent.lower() == 'true'
    
    if not stay_permanent:
        # Temporary move - Norwegian residency continues
        resident_other_country = data.get('resident_other_country')
        if resident_other_country is None:
            return JsonResponse({
                'status': 'needs_info',
                'next_question': 'other_residency',
                'question_text': f'Vil du bli skattepliktig i {destination_country}?',
                'question_type': 'boolean',
                'field_name': 'resident_other_country'
            })
        
        # FIX: Convert string to boolean if needed
        if isinstance(resident_other_country, str):
            resident_other_country = resident_other_country.lower() == 'true'
        
        if resident_other_country:
            return JsonResponse({
                'status': 'complete',
                'outcome': 'double_tax_treaty',
                'title': '⚖️ Dobbel Skatteplikt (Midlertidig Flytting)',
                'details': f'Norsk skatteplikt fortsetter (midlertidig flytting) OG du blir skattepliktig i {destination_country}.',
                'recommendation': 'treaty_assessment',
                'treaty_countries': ['Norway', destination_country]
            })
        else:
            return JsonResponse({
                'status': 'complete',
                'outcome': 'continuing_norwegian_residency_single',
                'title': '🇳🇴 Norsk Skatteplikt Fortsetter',
                'details': f'Din norske skatteplikt fortsetter (midlertidig flytting) og du vil ikke bli skattepliktig i {destination_country}.'
            })
    
    # Permanent move - complex decision tree
    resident_10_years = data.get('resident_10_years')
    if resident_10_years is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'residency_duration',
            'question_text': 'Har du vært norsk skattepliktig i mer enn 10 år?',
            'question_type': 'boolean',
            'field_name': 'resident_10_years'
        })
    
    days_in_norway = data.get('days_in_norway')
    if days_in_norway is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'days_in_norway',
            'question_text': f'Hvor mange dager vil du oppholde deg i Norge i {income_year}?',
            'question_type': 'number',
            'field_name': 'days_in_norway'
        })
    
    # Follow the exact leaving app decision tree
    days_in_norway = int(days_in_norway)
    
    if resident_10_years:
        # More than 10 years resident
        if days_in_norway > 61:
            # Continues as resident
            resident_other_country = data.get('resident_other_country')
            if resident_other_country is None:
                return JsonResponse({
                    'status': 'needs_info',
                    'next_question': 'other_residency',
                    'question_text': f'Vil du bli skattepliktig i {destination_country}?',
                    'question_type': 'boolean',
                    'field_name': 'resident_other_country'
                })
            
            if resident_other_country:
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'double_tax_treaty',
                    'title': '⚖️ Dobbel Skatteplikt',
                    'details': f'Norsk skatteplikt fortsetter (>61 dager, >10 år) OG du blir skattepliktig i {destination_country}.',
                    'recommendation': 'treaty_assessment',
                    'treaty_countries': ['Norway', destination_country]
                })
            else:
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'continuing_norwegian_residency_single',
                    'title': '🇳🇴 Norsk Skatteplikt Fortsetter',
                    'details': f'Norsk skatteplikt fortsetter (>61 dager, >10 år) og du vil ikke bli skattepliktig i {destination_country}.'
                })
        else:
            # ≤61 days - check home access
            access_to_home = data.get('access_to_home')
            if access_to_home is None:
                return JsonResponse({
                    'status': 'needs_info',
                    'next_question': 'home_access',
                    'question_text': 'Vil du ha tilgang til bolig i Norge?',
                    'question_type': 'boolean',
                    'field_name': 'access_to_home'
                })
            
            if access_to_home:
                # Has home access - continues as resident
                resident_other_country = data.get('resident_other_country')
                if resident_other_country is None:
                    return JsonResponse({
                        'status': 'needs_info',
                        'next_question': 'other_residency',
                        'question_text': f'Vil du bli skattepliktig i {destination_country}?',
                        'question_type': 'boolean',
                        'field_name': 'resident_other_country'
                    })
                
                if resident_other_country:
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'double_tax_treaty',
                        'title': '⚖️ Dobbel Skatteplikt',
                        'details': f'Norsk skatteplikt fortsetter (tilgang til bolig, >10 år) OG du blir skattepliktig i {destination_country}.',
                        'recommendation': 'treaty_assessment',
                        'treaty_countries': ['Norway', destination_country]
                    })
                else:
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'continuing_norwegian_residency_single',
                        'title': '🇳🇴 Norsk Skatteplikt Fortsetter',
                        'details': f'Norsk skatteplikt fortsetter (tilgang til bolig, >10 år) og du vil ikke bli skattepliktig i {destination_country}.'
                    })
            else:
                # No home access - check 3-year rule
                days_home_three_years = data.get('days_home_three_years')
                if days_home_three_years is None:
                    return JsonResponse({
                        'status': 'needs_info',
                        'next_question': 'three_year_rule',
                        'question_text': 'Vil du oppholde deg >61 dager eller ha tilgang til bolig i Norge i løpet av de 3 årene etter flytting?',
                        'question_type': 'boolean',
                        'field_name': 'days_home_three_years'
                    })
                
                if days_home_three_years:
                    # 3-year connection - continues
                    resident_other_country = data.get('resident_other_country')
                    if resident_other_country is None:
                        return JsonResponse({
                            'status': 'needs_info',
                            'next_question': 'other_residency',
                            'question_text': f'Vil du bli skattepliktig i {destination_country}?',
                            'question_type': 'boolean',
                            'field_name': 'resident_other_country'
                        })
                    
                    if resident_other_country:
                        return JsonResponse({
                            'status': 'complete',
                            'outcome': 'double_tax_treaty',
                            'title': '⚖️ Dobbel Skatteplikt',
                            'details': f'Norsk skatteplikt fortsetter (3-års tilknytning, >10 år) OG du blir skattepliktig i {destination_country}.',
                            'recommendation': 'treaty_assessment',
                            'treaty_countries': ['Norway', destination_country]
                        })
                    else:
                        return JsonResponse({
                            'status': 'complete',
                            'outcome': 'continuing_norwegian_residency_single',
                            'title': '🇳🇴 Norsk Skatteplikt Fortsetter',
                            'details': f'Norsk skatteplikt fortsetter (3-års tilknytning, >10 år) og du vil ikke bli skattepliktig i {destination_country}.'
                        })
                else:
                    # Residency terminates
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'termination_tax_residency',
                        'title': '✅ Norsk Skatteplikt Opphører',
                        'details': f'Din norske skatteplikt opphører (≤61 dager, ingen tilgang til bolig, ingen 3-års tilknytning, >10 år bosatt).'
                    })
    else:
        # ≤10 years resident
        if days_in_norway > 61:
            # Continues as resident
            resident_other_country = data.get('resident_other_country')
            if resident_other_country is None:
                return JsonResponse({
                    'status': 'needs_info',
                    'next_question': 'other_residency',
                    'question_text': f'Vil du bli skattepliktig i {destination_country}?',
                    'question_type': 'boolean',
                    'field_name': 'resident_other_country'
                })
            
            if resident_other_country:
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'double_tax_treaty',
                    'title': '⚖️ Dobbel Skatteplikt',
                    'details': f'Norsk skatteplikt fortsetter (>61 dager, ≤10 år) OG du blir skattepliktig i {destination_country}.',
                    'recommendation': 'treaty_assessment',
                    'treaty_countries': ['Norway', destination_country]
                })
            else:
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'continuing_norwegian_residency_single',
                    'title': '🇳🇴 Norsk Skatteplikt Fortsetter',
                    'details': f'Norsk skatteplikt fortsetter (>61 dager, ≤10 år) og du vil ikke bli skattepliktig i {destination_country}.'
                })
        else:
            # ≤61 days - check home access
            access_to_home = data.get('access_to_home')
            if access_to_home is None:
                return JsonResponse({
                    'status': 'needs_info',
                    'next_question': 'home_access',
                    'question_text': 'Vil du ha tilgang til bolig i Norge?',
                    'question_type': 'boolean',
                    'field_name': 'access_to_home'
                })
            
            if access_to_home:
                # Has home access - continues
                resident_other_country = data.get('resident_other_country')
                if resident_other_country is None:
                    return JsonResponse({
                        'status': 'needs_info',
                        'next_question': 'other_residency',
                        'question_text': f'Vil du bli skattepliktig i {destination_country}?',
                        'question_type': 'boolean',
                        'field_name': 'resident_other_country'
                    })
                
                if resident_other_country:
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'double_tax_treaty',
                        'title': '⚖️ Dobbel Skatteplikt',
                        'details': f'Norsk skatteplikt fortsetter (tilgang til bolig, ≤10 år) OG du blir skattepliktig i {destination_country}.',
                        'recommendation': 'treaty_assessment',
                        'treaty_countries': ['Norway', destination_country]
                    })
                else:
                    return JsonResponse({
                        'status': 'complete',
                        'outcome': 'continuing_norwegian_residency_single',
                        'title': '🇳🇴 Norsk Skatteplikt Fortsetter',
                        'details': f'Norsk skatteplikt fortsetter (tilgang til bolig, ≤10 år) og du vil ikke bli skattepliktig i {destination_country}.'
                    })
            else:
                # Residency terminates
                return JsonResponse({
                    'status': 'complete',
                    'outcome': 'termination_tax_residency',
                    'title': '✅ Norsk Skatteplikt Opphører',
                    'details': f'Din norske skatteplikt opphører (≤61 dager, ingen tilgang til bolig, ≤10 år bosatt).'
                })

def handle_treaty_assessment(data):
    """Handle treaty assessment with exact same logic as treaty app"""
    
    # Extract countries
    country1 = data.get('country1', 'Norway')
    country2 = data.get('country2')
    
    if not country2:
        return JsonResponse({'error': 'Partner country required for treaty assessment'}, status=400)
    
    # EXACT SAME LOGIC AS TREATY APP - OECD tie-breaker rules
    permanent_home_treaty = data.get('permanent_home_treaty')
    if permanent_home_treaty is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'permanent_home',
            'question_text': f'I hvilket land har du et fast hjem tilgjengelig?',
            'question_type': 'select',
            'field_name': 'permanent_home_treaty',
            'options': [
                {'value': '', 'label': 'Velg...'},
                {'value': 'norway', 'label': 'Kun Norge'},
                {'value': country2.lower(), 'label': f'Kun {country2}'},
                {'value': 'both', 'label': 'Begge land'},
                {'value': 'none', 'label': 'Ingen av landene'}
            ]
        })
    
    # Step 1: Permanent Home test
    if permanent_home_treaty == 'norway':
        return JsonResponse({
            'status': 'complete',
            'outcome': 'norway_resident',
            'title': '🇳🇴 Norsk Skattepliktig (Traktat)',
            'details': f'Du anses som norsk skattepliktig under Norge-{country2} skatteavtalen (fast hjem kun i Norge).',
            'determining_factor': 'Permanent Home'
        })
    elif permanent_home_treaty == country2.lower():
        return JsonResponse({
            'status': 'complete',
            'outcome': 'other_country_resident',
            'title': f'🏠 {country2} Skattepliktig (Traktat)',
            'details': f'Du anses som {country2} skattepliktig under Norge-{country2} skatteavtalen (fast hjem kun i {country2}).',
            'determining_factor': 'Permanent Home'
        })
    
    # Need to proceed to center of vital interests
    center_of_vital_interests = data.get('center_of_vital_interests')
    if center_of_vital_interests is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'vital_interests',
            'question_text': f'I hvilket land er ditt livssentrum (nærmeste personlige og økonomiske relasjoner)?',
            'question_type': 'select',
            'field_name': 'center_of_vital_interests',
            'options': [
                {'value': '', 'label': 'Velg...'},
                {'value': 'norway', 'label': 'Norge'},
                {'value': country2.lower(), 'label': country2},
                {'value': 'unclear', 'label': 'Kan ikke fastslås'}
            ]
        })
    
    # Step 2: Center of vital interests test
    if center_of_vital_interests == 'norway':
        return JsonResponse({
            'status': 'complete',
            'outcome': 'norway_resident',
            'title': '🇳🇴 Norsk Skattepliktig (Traktat)',
            'details': f'Du anses som norsk skattepliktig under Norge-{country2} skatteavtalen (livssentrum i Norge).',
            'determining_factor': 'Livssentrum'
        })
    elif center_of_vital_interests == country2.lower():
        return JsonResponse({
            'status': 'complete',
            'outcome': 'other_country_resident',
            'title': f'🏠 {country2} Skattepliktig (Traktat)',
            'details': f'Du anses som {country2} skattepliktig under Norge-{country2} skatteavtalen (livssentrum i {country2}).',
            'determining_factor': 'Livssentrum'
        })
    
    # Need to proceed to habitual abode
    habitual_abode = data.get('habitual_abode')
    if habitual_abode is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'habitual_abode',
            'question_text': f'I hvilket land har du vanlig oppholdssted (hvor du vanligvis bor)?',
            'question_type': 'select',
            'field_name': 'habitual_abode',
            'options': [
                {'value': '', 'label': 'Velg...'},
                {'value': 'norway', 'label': 'Norge'},
                {'value': country2.lower(), 'label': country2},
                {'value': 'unclear', 'label': 'Kan ikke fastslås'}
            ]
        })
    
    # Step 3: Habitual abode test
    if habitual_abode == 'norway':
        return JsonResponse({
            'status': 'complete',
            'outcome': 'norway_resident',
            'title': '🇳🇴 Norsk Skattepliktig (Traktat)',
            'details': f'Du anses som norsk skattepliktig under Norge-{country2} skatteavtalen (vanlig oppholdssted i Norge).',
            'determining_factor': 'Vanlig Oppholdssted'
        })
    elif habitual_abode == country2.lower():
        return JsonResponse({
            'status': 'complete',
            'outcome': 'other_country_resident',
            'title': f'🏠 {country2} Skattepliktig (Traktat)',
            'details': f'Du anses som {country2} skattepliktig under Norge-{country2} skatteavtalen (vanlig oppholdssted i {country2}).',
            'determining_factor': 'Vanlig Oppholdssted'
        })
    
    # Need to proceed to nationality
    nationality = data.get('nationality')
    if nationality is None:
        return JsonResponse({
            'status': 'needs_info',
            'next_question': 'nationality',
            'question_text': f'Hva er ditt statsborgerskap?',
            'question_type': 'select',
            'field_name': 'nationality',
            'options': [
                {'value': '', 'label': 'Velg...'},
                {'value': 'norway', 'label': 'Norsk'},
                {'value': country2.lower(), 'label': f'{country2}'},
                {'value': 'other', 'label': 'Annet statsborgerskap'},
                {'value': 'dual', 'label': 'Dobbelt statsborgerskap (begge land)'}
            ]
        })
    
    # Step 4: Nationality test
    if nationality == 'norway':
        return JsonResponse({
            'status': 'complete',
            'outcome': 'norway_resident',
            'title': '🇳🇴 Norsk Skattepliktig (Traktat)',
            'details': f'Du anses som norsk skattepliktig under Norge-{country2} skatteavtalen (norsk statsborgerskap).',
            'determining_factor': 'Statsborgerskap'
        })
    elif nationality == country2.lower():
        return JsonResponse({
            'status': 'complete',
            'outcome': 'other_country_resident',
            'title': f'🏠 {country2} Skattepliktig (Traktat)',
            'details': f'Du anses som {country2} skattepliktig under Norge-{country2} skatteavtalen ({country2} statsborgerskap).',
            'determining_factor': 'Statsborgerskap'
        })
    else:
        # Mutual agreement procedure
        return JsonResponse({
            'status': 'complete',
            'outcome': 'mutual_agreement',
            'title': '⚖️ Gjensidig Avtalebehandling Kreves',
            'details': f'Skatteavtalens regler kan ikke avgjøre din skatteplikt. Saken må løses gjennom gjensidig avtale mellom norske og {country2} skattemyndigheter.',
            'determining_factor': 'Gjensidig Avtalebehandling'
        })
